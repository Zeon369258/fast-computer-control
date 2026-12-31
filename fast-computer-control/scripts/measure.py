# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
import subprocess,sys,os,json,tempfile,time,statistics
from pathlib import Path
import win32gui as g,win32process as wp
base=Path(__file__).resolve().parent
clock=time.perf_counter_ns
class Client:
    def __init__(self,server,pid=None):
        t=clock()
        env=os.environ.copy()
        if pid is not None:
            env.update(FCC_PID=str(pid),FCC_URL='http://127.0.0.1:49731/',FCC_TITLES='FCC Source|FCC Target')
        self.p=subprocess.Popen([sys.executable,'-B',str(server)],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        self.i=0
        self.meta=self.rpc('initialize',dict(protocolVersion='2025-11-25',capabilities={},clientInfo=dict(name='bench',version='2')))
        self.rpc('notifications/initialized',{},True)
        self.start=(clock()-t)/1e6
        self.tools=self.rpc('tools/list',{})['tools']
    def rpc(self,method,params,notify=False):
        self.i+=1
        req=dict(jsonrpc='2.0',method=method,params=params)
        if not notify:req['id']=self.i
        self.p.stdin.write(json.dumps(req).encode()+b'\n')
        self.p.stdin.flush()
        if notify:return
        r=json.loads(self.p.stdout.readline())
        if r['id']!=self.i or 'error' in r: raise RuntimeError(r)
        return r['result']
    def call(self,name,args,fail=False):
        r=self.rpc('tools/call',dict(name=name,arguments=args))
        if bool(r.get('isError'))!=fail:raise RuntimeError(r)
        return r['content'][0]['text']
    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=15)
def test(pid,server,n):
    c=Client(server,pid)
    def edit(op,before='',value='Demo123',target='FCC Target'):
        return dict(target=target,actions=[dict(op=op,before=before,value=value,**({'source':'FCC Source'} if op=='copy' else {}))])
    results={'start':c.start,'meta':c.meta['serverInfo']}
    try:
        for bad in [edit('write',target='Unknown'),edit('write',before='wrong'),edit('copy',value='wrong')]:
            c.call('edit_batch',bad,True)
        for op in (['input','copy','form'] if len(c.tools)==3 else ['input','copy','directed','form']):
            if op=='form':
                t=clock()
                c.call('open_local',{})
                results['open']=(clock()-t)/1e6
                args=dict(fields={f'Field {i}':f'Demo{i}' for i in range(1,7)},check_button='Check',expected='PASS')
            else:args=edit(op)
            ts=[]
            for i in range(n+1):
                if os.getenv('SETTLE'):time.sleep(.02)
                t=clock()
                text=c.call('form' if op=='form' else 'edit_batch',args)
                if text!='verified': raise ValueError('verification')
                ts.append(round((clock()-t)/1e6,4))
                if op!='form':c.call('edit_batch',edit('write','Demo123',''))
            results[op]=ts
            print(op,statistics.median(ts[1:]),'max',max(ts[1:]),flush=True)
        if any(x['name']=='auto' for x in c.tools):
            def route(*jobs):return json.loads(c.call('auto',dict(jobs=jobs)))
            status=dict(kind='status')
            result=route(status,dict(**edit('write',value='中文')),dict(**edit('write','中文','')),dict(**args),status)
            if result[0]!=result[-1] or not result[0]['browser']: raise ValueError('session')
            results['auto']=result
        print(json.dumps(results),flush=True)
    finally:c.close()
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as root:
        stop=Path(root)/'stop'
        with subprocess.Popen([sys.executable,'-B',str(base/'fixture.py'),str(stop)],stdout=subprocess.PIPE,text=True) as child:
            try:
                pid=int(child.stdout.readline().strip() or 0)
                if not pid: raise RuntimeError('fixture')
                w=g.FindWindow(None,'FCC Target')
                if not w or wp.GetWindowThreadProcessId(w)[1]!=pid:raise RuntimeError('window')
                limit=time.monotonic()+5
                while g.GetForegroundWindow()!=w and time.monotonic()<limit: time.sleep(.05)
                if g.GetForegroundWindow()!=w:raise RuntimeError("Test needs foreground")
                test(pid,sys.argv[1] if len(sys.argv)>1 else base/'server.py',int(sys.argv[2]) if len(sys.argv)>2 else 31)
            finally:
                stop.touch()
                try: child.wait(3)
                except subprocess.TimeoutExpired:child.terminate()
