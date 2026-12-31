# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
from measure import Client,base,clock
import json,statistics
c=Client(base/'server.py')
try:
    def auto(*jobs,fail=False):return c.call('auto',dict(jobs=jobs),fail)
    status=dict(kind='status')
    def job(i):return dict(kind='wps',rows=[[f'样本{j}',i+j,j*2] for j in range(100)])
    ts=[]
    for i in range(12):
        t=clock()
        r=json.loads(auto(job(i),status))
        ts.append(round((clock()-t)/1e6,4))
        if i==0:first=r
        if first!=r or not r[0]['verified'] or r[0]['cells']!=300: raise ValueError('reuse or cells')
    auto(dict(kind='wps',rows=[['=1+1']]),fail=True)
    auto(dict(kind='wps',rows=[['wrong'],[3,4]]),fail=True)
    print(json.dumps(dict(result=first,ms=ts,median=statistics.median(ts[1:]),rejected=2)))
finally:c.close()
