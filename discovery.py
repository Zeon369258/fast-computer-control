# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Read only skill and MCP discovery from a fresh local Codex process."""
import json,sys,os,subprocess,threading
name='fast-computer-control'
p=subprocess.Popen([sys.argv[1],'app-server'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
timer=threading.Timer(50,p.terminate)
timer.start()
def send(i,method,params):
    m={'jsonrpc':'2.0','method':method,'params':params}
    if i:m['id']=i
    p.stdin.write(json.dumps(m).encode()+b'\n')
    p.stdin.flush()
    if i:
        for line in p.stdout:
            a=json.loads(line)
            if a.get('id')==i:
                if 'error' in a:raise RuntimeError(a['error']['code'])
                return a['result']
        raise TimeoutError(method)
try:
    send(1,'initialize',dict(clientInfo=dict(name='fcc_check',title='FCC',version='0.6.4'),capabilities={'experimentalApi':True}))
    send(None,'initialized',{})
    skills=send(2,'skills/list',dict(cwds=[os.getcwd()],forceReload=True))
    matches=[s['enabled'] for x in skills['data'] for s in x['skills'] if s['name']==name]
    print('skill enabled',matches,flush=True)
    servers=send(3,'mcpServerStatus/list',dict(serverName=name,detail='toolsAndAuthOnly'))
    tools=[sorted(x['tools']) for x in servers['data'] if x['name']==name]
    print('MCP tools',tools,flush=True)
    if matches!=[True] or tools!=[['auto','edit_batch','form','open_local']]:raise RuntimeError('discovery')
finally:
    p.stdin.close()
    try:p.wait(4)
    except subprocess.TimeoutExpired:p.terminate()
    timer.cancel()

