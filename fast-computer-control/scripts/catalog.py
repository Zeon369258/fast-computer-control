# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Routing hints, never authorization. No installation or network probing."""
import json
from pathlib import Path
from native import require

CATALOG=json.loads(Path(__file__).with_name('catalog.json').read_text('utf8'))
ALIASES={k:key for key,v in CATALOG.items() for k in [key,*v['aliases']]}
EXES={key:set(v['exe']) for key,v in CATALOG.items() if v['exe']}

def alias(name):
    require(isinstance(name,str) and 0<len(name.strip())<=80,'application')
    name=name.strip().lower()
    return ALIASES.get(name,name)

def describe(job):
    from apps import policy
    require(set(job)<={'kind','app','group'},'catalog options')
    configured=policy()
    if 'app' in job:
        key=alias(job['app'])
        require(key in CATALOG or key in configured,'unknown application')
        entry=CATALOG.get(key,{})
        cfg=configured.get(key,{})
        return dict(route='catalog',executed=False,app=key,
            native_hint=entry.get('exe',[]),hosts=entry.get('hosts',[]),
            configured=key in configured,read=cfg.get('read') is True,
            navigation=bool(cfg.get('tabs')),search=bool(cfg.get('search_ids')),
            next_jobs=(['app:locate'] if key in configured else [])+
            (['chrome:bind'] if entry.get('hosts') else [])+
            (['wps:scratch'] if key=='wps' else []))
    group=job.get('group')
    names=[k for k,v in CATALOG.items() if not group or v['group']==group]
    require(names,'group')
    return dict(route='catalog',executed=False,names=names,count=len(names))
