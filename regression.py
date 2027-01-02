# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
import os,sys,unittest.mock as m
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'fast-computer-control/scripts'))
import accelerate as a
from contextlib import ExitStack
os.environ['FCC_SITES']='{"https://example.org":{"paths":["/"],"title":"Example Domain"}}'
with ExitStack() as stack:
    job=dict(kind='web',url='https://example.org/')
    for problem in [ValueError('scope'),ConnectionResetError()]:
        with m.patch.object(a.Public,'direct',side_effect=problem),m.patch.object(a.Public,'navigate',return_value='test') as browse:
            try:r=a.run(job,stack,{})
            except ValueError:assert not browse.called and isinstance(problem,ValueError)
            else:assert r['fallback']=='https_connection' and browse.call_count==1
    for url in ['http://example.org/','https://example.org/unknown','https://example.org/?x','https://example.org@evil.tld/']:
        try:a.run(dict(job,url=url),stack,{})
        except (ValueError,KeyError):pass
        else:raise AssertionError(url)
    print('read fallback and scope PASS')
    import server
    with m.patch.object(server,'perform',side_effect=[{},TimeoutError(),{}]) as f:
        try:server.auto([job]*3)
        except RuntimeError as e:assert f.call_count==2 and 'stop' in str(e)
        else:raise AssertionError('batch')
    print('no replay PASS')

import routes,json,gzip
from unittest.mock import patch
os.environ['FCC_ENABLE']='inspect'
def counts(names):return {n:{'app':n,'visible_windows':0} for n in names}
w={'kind':'inspect','app':'wechat'}
c={'kind':'inspect','app':'wecom'}
with patch.object(routes,'window_counts',side_effect=counts) as live:
    rows=json.loads(server.auto([w,c,w,{'kind':'status'},w,w]))
    assert [x.args[0] for x in live.call_args_list]==[['wechat','wecom'],['wechat'],['wechat'],['wechat']]
    assert [r.get('app') for r in rows]==['wechat','wecom','wechat',None,'wechat','wechat']
    os.environ['FCC_ENABLE']=''
    try:server.auto([w,c])
    except RuntimeError:pass
    else:raise AssertionError('disabled')
    assert live.call_count==4
print('adjacent metadata grouping / freshness / opt-in passed')
os.environ['FCC_ENABLE']='inspect'
with patch.object(routes,'window_counts',side_effect=counts) as live:
    try:server.auto([dict(kind='inspect',app='unsupported'),w])
    except RuntimeError:pass
    else:raise AssertionError('unapproved app')
    assert live.call_count==0
    server.auto([w,c])
    server.auto([w,c])
    assert live.call_count==2
print('invalid app and separate requests passed')

# Feed a fake HTTPS response directly to the reader. No network access.
with ExitStack() as stack:
    site=a.Public(stack,dict(origin='https://example.org',paths=['/'],title='Example'))
    site.http=m.Mock()
    reply=site.http.getresponse.return_value
    reply.status=200
    page=b'<title>Example</title><h1>Text</h1>'
    for coding,body,valid in [
        ('identity',page,True),('gzip',gzip.compress(page),True),
        ('gzip',b'bad',False),('gzip',gzip.compress(page)[:-4],False),
        ('br',page,False),('gzip',gzip.compress(page+b' '*(4*1024*1024)),False),
        ('identity',page+b' '*(4*1024*1024),False)]:
        reply.read.return_value=body
        reply.getheader.side_effect=lambda name,default: 'text/html' if name=='Content-Type' else coding
        try:values=site.direct('/')
        except (OSError,EOFError,ValueError):
            assert not valid
        else:
            assert valid and values=={'title':'Example','h1':'Text'}
    assert site.http.request.call_count==7
print('response limits and malformed encodings passed')

# CSV is parsed as data. The browser count excludes the header.
from tempfile import TemporaryDirectory
from download import valid_csv
with TemporaryDirectory() as folder:
    sample = Path(folder) / 'data.csv'
    for encoding in ('utf-8-sig', 'gb18030'):
        sample.write_bytes('ID,Name\r\n001,"a,b"\r\n002,"two\nlines"'.encode(encoding))
        assert valid_csv(sample, encoding, 2)
        assert not valid_csv(sample, encoding, 1)
        assert not valid_csv(sample, encoding, 3)
    for invalid in (b'', b'a,b\n1', b'a,b\n1,2,3', b'a,b\n1,"x', b'a,b\n1,\0', b'a,b\n1,\xff', b',\n1,2'):
        sample.write_bytes(invalid)
        assert not valid_csv(sample, 'utf-8-sig', 1)
print('CSV encoding, shape, row count and quoting passed')
from apps import matches,alias
assert alias('飞书') == alias('Lark') == 'feishu'
assert matches('ref ABC total JPY 12,345.67', ['ABC', '12,345.67'])
for value in ('345.67', '12,345', '12345', '67'):
    assert not matches('JPY 12,345.67', [value])
assert not matches('visible label', ['visible', 'absent'])
print('UIA aliases and partial amount filters passed')

from catalog import ALIASES,CATALOG,EXES
from bridge import compare,capture
assert len(ALIASES)==sum(1+len(v['aliases']) for v in CATALOG.values())
assert len(set.union(*EXES.values()))==sum(map(len,EXES.values()))
for name in ['微信','企微','WPS','飞书','钉钉','记事本','资源管理器']:
    assert alias(name) in EXES
for name in ['小红书','知乎','抖音','TikTok','X','Facebook','Instagram']:
    assert CATALOG[alias(name)]['hosts']
def line(key,amount=100):
    return [key,'2026-12-31','JPY',amount]
result=compare(dict(kind='reconcile',left=[line('001'),line('2'),line('3'),line('3'),line('4')],
                    right=[line('001'),line('2',101),line('3'),line('1')]))
assert result['counts']==dict(equal=1,different=1,duplicate=1,left_only=1,right_only=1)
assert not result['truncated']
for value in ['100',10.5,True]:
    try:compare(dict(kind='reconcile',left=[line('a',value)],right=[line('a')]))
    except ValueError:pass
    else:raise AssertionError('minor units')
source=dict(app='sample',window=1,pid=2,terms=['label'])
dest=[]
def stop_second(job):
    if job['window']==2:raise ValueError('changed')
    return dict(app='sample',text='label')
try:capture(dict(kind='capture',armed=True,sources=[source,dict(source,window=2)]),stop_second,dest.append)
except ValueError:pass
else:raise AssertionError('partial handoff')
assert not dest
print('catalog, reconciliation and guarded handoff passed')

from ledger import ledger
def totals(debits,refs):
    return ledger(dict(kind='ledger',currency='USD',base='EUR',rate='0.50',
        left=[[str(i),v,None] for i,v in enumerate(debits)],
        right=[[str(i),1,v] for i,v in enumerate(refs)]))
assert totals([1],[None])['estimate']==1
assert totals([1,2,3],[3])['groups'][0]['status']=='ambiguous'
assert totals([2,4],[2,6])['unassigned']==[0,1]
assert totals([2,4],[6])['unassigned']==[]
assert totals([2,4],[3])['groups'][0]['status']=='no_match'
assert totals([1]*17,[3])['groups'][0]['status']=='over_limit'
for invalid in [0,True,1.1,-3]:
    try:totals([invalid],[None])
    except ValueError:pass
    else:raise AssertionError('bad amount accepted')
print('ledger grouping, overlap, ambiguity, rounding and limits passed')

import background as bg
def first(**job):
    return json.loads(server.auto([job]))[0]
assert first(app='feishu',query='sample')['reason']=='choose_search_scope'
for op in bg.INTERACTIVE:
    assert first(app='feishu',op=op,armed=True)['reason']=='foreground_disabled'
assert first(app='excel',op='sessions')['executed'] is False
assert first(app='jst',op='lookup',sku='sample',warehouse=0)['arguments']['warehouse']==0
assert first(app='notion',op='search',workspace='test',query='sample')['tool'].endswith('notion_search')
job=dict(app='feishu',op='messages',query='sample')
auth=dict(brand='feishu',identities=dict(user=dict(available=True,tokenStatus='valid',scope='search:message')))
with m.patch.object(bg,'cli_path',return_value=None):
    assert first(**job)['reason']=='api_missing'
with m.patch.object(bg,'cli_path',return_value='test'),m.patch.object(bg,'invoke') as call:
    call.side_effect=[auth,dict(ok=True,identity='user',data=dict(messages=[]))]
    assert first(**job)['data']==dict(messages=[]) and call.call_count==2
    call.side_effect=[auth,dict(ok=True,identity='bot',data=dict(messages=[]))]
    assert not first(**job)['executed']
    call.side_effect=[auth]
    assert first(**dict(job,op='pending'))['reason']=='check_user_and_scope'
    call.side_effect=[auth,TimeoutError()]
    assert len(json.loads(server.auto([job,job])))==1
    for extra in [dict(query='--help'),dict(unknown='cmd'),dict(since='2026-01-01',until='2026-01-02')]:
        try:first(**dict(job,**extra))
        except RuntimeError:pass
        else:raise AssertionError('invalid filter')
print('Background API, host MCP, identity and no foreground PASS')

from fallback import empty,follow
page=dict(tasks=[],count=0,has_more=False)
request=dict(app='feishu',op='handled',query='sample')
receipt=dict(data=page,identity='user',scope='handled',executed=True)
assert empty(request,receipt)
for opt in [dict(since='date'),dict(cursor='page'),dict(op='messages')]:
    assert not empty(dict(request,**opt),receipt)
for change in [dict(tasks=[1]),dict(count=1),dict(has_more=True),dict(total=2)]:
    assert not empty(request,dict(receipt,data=dict(page,**change)))
for change in [dict(identity='bot'),dict(executed=False),dict(scope='pending'),dict(data={})]:
    assert not empty(request,dict(receipt,**change))
with m.patch('apps.policy',return_value=dict(feishu=dict(empty_search_button='test',read=True))),m.patch('apps.run') as run:
    assert follow(dict(request,foreground=False),receipt)==receipt
    run.assert_not_called()
    run.side_effect=[dict(window=1,pid=2,bound=True),dict(cards=[['sample']])]
    assert follow(request,receipt)['fallback']=='loaded_search'
    assert run.call_count==2
assert not server.needs_indicator(dict(kind='app',op='read'))
assert server.needs_indicator(dict(kind='app',op='query',foreground=True))
print('Verified empty first page and local client boundaries PASS')
