# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Two fresh processes, local-only synthetic data and no desktop input."""
from pathlib import Path
import json,os,subprocess,sys,tempfile,time
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'fast-computer-control/scripts'))
from routine import Routine,workflow
import server,indicator
def invoke(job):
    request={'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'name':'auto','arguments':{'jobs':[job]}}}
    p=subprocess.run([sys.executable,'-B',server.__file__],input=json.dumps(request).encode()+b'\n',
                     capture_output=True,check=True,timeout=15)
    r=json.loads(p.stdout)['result']
    if r.get('isError'):return None
    return json.loads(r['content'][0]['text'])[0]

with tempfile.TemporaryDirectory() as temp,patch.dict(os.environ,CODEX_HOME=temp):
    scope='private-account-sample'
    j=dict(kind='ledger',left=[['private-item',43210,None]],right=[['private-claim',43210,43210]],
           currency='USD',base='CNY',rate='1')
    task=dict(kind='workflow',scope=scope,steps=[j])
    a=invoke(task)
    assert a['memory']['phase']=='learn'
    assert invoke(dict(kind='workflow',scope=scope,op='recall'))['recipes']==[dict(recipe=a['recipe'],steps=['ledger'])]
    file=next(Path(temp).rglob(a['recipe']+'.json'))
    original=file.read_bytes()
    assert b'private' not in original and b'43210' not in original
    inputs={k:v for k,v in j.items() if k!='kind'}
    inputs['left']=[['next',200,None]]
    replay=dict(kind='workflow',scope=scope,op='reuse',recipe=a['recipe'],inputs=[inputs])
    b=invoke(replay)
    assert b['memory']['phase']=='reuse' and b['results'][0]['charged']==200
    saved=file.read_bytes()
    for bad in [dict(scope='other'),dict(inputs=[]),dict(inputs=[dict(inputs,op='query')]),
                dict(inputs=[dict(inputs,left=[])]),dict(recipe='../escape')]:
        assert invoke(dict(replay,**bad)) is None and file.read_bytes()==saved
    r=Routine(scope,['read'])
    def slow():time.sleep(.015);return 1
    assert r.read('label',dict(fast=lambda:1,slow=slow),bool)==1
    r.commit(['read'])
    r=Routine(scope,['read'])
    assert r.read('label',dict(slow=lambda:1/0,fast=lambda:2),bool)==2
    assert list(r.times)==['label.fast']
    r=Routine('other',['read'])
    try:r.read('label',dict(first=lambda:1,wrong=lambda:2),bool)
    except ValueError:pass
    else:raise AssertionError('accepted inconsistent reads')
    assert not r.path.exists()
    with patch.object(indicator.api,'GetLastInputInfo',return_value=1),patch.object(indicator.api,'GetTickCount',side_effect=[2,500,700]),patch.object(indicator.g,'GetForegroundWindow',return_value=4):
        ring=indicator.Ring()
        ring.yield_to_user(4)
        assert ring.pauses==1
    with patch.object(indicator.g,'GetForegroundWindow',return_value=5):
        try:ring.yield_to_user(4)
        except indicator.Cancelled:pass
        else:raise AssertionError('changed window')
print('PASS fresh-process reuse, new values, privacy, scope, mismatch, no replay, pause and focus stop')
