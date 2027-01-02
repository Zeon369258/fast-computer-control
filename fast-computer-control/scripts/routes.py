# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Read-only capability routing, no screenshots, contacts or device IDs returned."""
from pathlib import Path
import json,os,subprocess
import win32gui as gui,win32process as wp
from native import guard,require
def window_counts(kinds):
    from office import image
    from catalog import alias, EXES as names
    original=list(kinds)
    kinds=[alias(k) for k in original]
    require(all(kind in names for kind in kinds),'app')
    counts=dict.fromkeys(kinds,0)
    lookup={exe:kind for kind in kinds for exe in names[kind]}
    identities={}
    def inspect(w,_):
        if gui.IsWindowVisible(w):
            try:
                pid=wp.GetWindowThreadProcessId(w)[1]
                if pid not in identities:identities[pid]=image(pid)
                kind=lookup.get(identities[pid])
                if kind:counts[kind]+=1
            except (OSError,ValueError):pass
        return True
    gui.EnumWindows(inspect,None)
    return {k:dict(app=alias(k),visible_windows=counts[alias(k)],mode='metadata-only') for k in original}

def window_inventory(kind):
    return window_counts([kind])[kind]

def route(job):
    guard()
    kind=job.get('kind')
    if kind=='office_online':
        device=job.get('machine')
        require(isinstance(device,str) and 1<=len(device)<=80,'device required')
        paths=[Path(base)/'ToDesk'/'todesk-cli.exe' for base in (os.getenv('ProgramFiles',''),os.getenv('ProgramFiles(x86)','')) if base]
        explicit=os.getenv('FCC_TODESK')
        exe=Path(explicit) if explicit else next((f for f in paths if f.is_file()),Path('missing'))
        require(exe.is_absolute() and exe.name.lower()=='todesk-cli.exe' and exe.is_file(),'ToDesk CLI missing')
        raw=subprocess.run([str(exe),'device','list','--json'],capture_output=True,check=True,timeout=8,creationflags=subprocess.CREATE_NO_WINDOW)
        data=json.loads(raw.stdout.decode('utf-8-sig'))
        matches=[v for v in data['data']['items'] if v['device_name'] in (device,device+'办公室') and v['platform']=='windows']
        require(data['success'] and len(matches)==1,'device ambiguous')
        return {'route':'ToDesk CLI','online':matches[0]['is_online']}
    if kind=='inspect':return window_inventory(job['app'])
    if kind=='sku':
        return {'route':'authorized inventory connector','executed':False,'reason':'use existing authorized Codex connector'}
    raise ValueError('unsupported')
