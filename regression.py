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
