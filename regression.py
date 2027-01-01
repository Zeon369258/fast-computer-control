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
