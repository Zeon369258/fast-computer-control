# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Opt-in real scenarios, no customer data written to reports."""
import sys,json
from measure import Client,base
def check(c,task):
    job={'kind':task}
    if task=='wechat':job.update(compare=True,foreground=True)
    elif task=='inventory':job['summary']=True
    elif task=='site':job.update(path='/products',compare=True)
    elif task=='navigation':job=dict(kind='site',path='/products',click=True)
    elif task=='remote_check':job.update(machine=sys.argv[2],armed=True)
    else:raise ValueError('scenario')
    def call(j):
        return json.loads(c.call('auto',dict(jobs=[j])))[0]
    if task=='remote_check':
        import remote
        h=remote.active(job['machine'])
        remote.a.ElementFromHandle(h).SetFocus()
        remote.wait_for(lambda:remote.g.GetForegroundWindow()==h)
        remote.time.sleep(.45)
    result=call(job)
    print(json.dumps(result,ensure_ascii=True),flush=True)
    if 'compare' in job:
        job.pop('compare')
        next_run=call(job)
        if next_run['result']!=result['result'] or next_run['route']!=min(result['medians_ms'],key=result['medians_ms'].get):raise ValueError('route')
        print('automatic selection verified',next_run['route'],next_run['ms'])
if __name__=='__main__':
    c=Client(base/'server.py')
    try:check(c,sys.argv[1])
    finally:c.close()
