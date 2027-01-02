# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""One authorized local search after a conclusively empty user API read."""
import time
from native import guard,require,gui,api

def empty(job,receipt):
    key={'messages':'messages','handled':'tasks','pending':'tasks','initiated':'instances'}.get(job['op'])
    data=receipt.get('data',{})
    return bool(key and receipt.get('executed') is True and receipt.get('identity')=='user'
                and receipt.get('scope')==job['op'] and data.get(key)==[]
                and data.get('has_more') is False and data.get('count',0)==0 and data.get('total',0)==0
                and not any(k in job for k in ('cursor','since','until')))

def follow(job,receipt):
    from apps import policy,run
    from control import desktop_control
    from indicator import takeover,Cancelled
    if not empty(job,receipt) or job.get('foreground') is False:return receipt
    cfg=policy().get('feishu',{})
    button=cfg.get('empty_search_button')
    if not button and job.get('foreground') is not True:return receipt
    if button and 'search_buttons' in cfg and button not in cfg['search_buttons']:
        return dict(receipt,reason='button_not_authorized',executed=False)
    if (cfg.get('read') is not True or cfg.get('result_cards') is False
            or cfg.get('search_input') is False or len(job['query'])>64):
        return dict(receipt,reason='client_search_not_authorized',executed=False)
    step='desktop_busy'
    try:
        with desktop_control():
            step='client_not_bound'
            bound=run(dict(app='feishu',op='adapt'))
            if not bound.get('bound'):return dict(receipt,reason=step,executed=False)
            h,pid=bound['window'],bound['pid']
            pin=dict(app='feishu',window=h,pid=pid)
            q=job['query']
            def read():
                return run(dict(pin,op='cards',query=q,terms=[q]))
            try:
                current=read()
            except ValueError:
                current=None
            if current is not None:
                return dict(receipt,client=current,fallback='loaded_search',client_scope='local candidates only')
            step='indicator_unavailable'
            with takeover():
                step='client_search_stopped'
                require((api.GetTickCount()-api.GetLastInputInfo())%2**32>=550,'user is active')
                def check():
                    guard()
                    require(not any(api.GetAsyncKeyState(i)&32768 for i in (1,2,16,17,18,91,92)),'busy')
                check()
                if gui.IsIconic(h):run(dict(pin,op='restore',armed=True))
                from desktop import a,find,one,pat,wait_for
                from searchbox import focused_search,fill
                def pinned():
                    check()
                    run(dict(pin,op='locate'))
                pinned()
                root=a.ElementFromHandle(h)
                require(not any('serp-container' in el.CurrentClassName.split() and not el.CurrentIsOffscreen
                                for el in find(root,50026)),'existing search')
                ids=[button] if button else cfg.get('search_buttons',[])
                require(isinstance(ids,list) and all(type(v) is str and v.strip() for v in ids),'search control')
                require(button or cfg.get('search_input') is True,'input disabled')
                target=one([el for el in find(root,50000) if el.CurrentAutomationId in ids
                            and el.CurrentName.strip().lower() in ('搜索','search','搜索（ctrl＋k）','search (ctrl+k)')
                            and el.CurrentIsEnabled and not el.CurrentIsOffscreen])
                pinned()
                if gui.GetForegroundWindow()!=h:
                    try:gui.SetForegroundWindow(h)
                    except api.error:pass
                pinned()
                if gui.GetForegroundWindow()!=h:
                    guard()
                    target.SetFocus()
                    wait_for(lambda:gui.GetForegroundWindow()==h,1)
                pinned()
                require(gui.GetForegroundWindow()==h,'focus')
                invoke=pat(target,'Invoke')
                pinned()
                require(gui.GetForegroundWindow()==h,'focus')
                invoke.Invoke()
                step='editor_not_confirmed'
                wait_for(lambda:focused_search(h,pid)=='',3)
                step='input_unverified'
                fill(h,pid,q,pinned)
                step='results_unverified'
                end=time.monotonic()+3
                previous=None
                while True:
                    guard()
                    require(gui.GetForegroundWindow()==h,'focus changed')
                    client=read()
                    if client['cards'] and previous==client['cards']:break
                    if time.monotonic()>end:break
                    previous=client['cards']
                    time.sleep(.18)
                pinned()
                require(gui.GetForegroundWindow()==h,'focus changed')
                return dict(receipt,client=client,fallback='orange_foreground',client_scope='local candidates only')
    except Cancelled:raise
    except Exception:
        return dict(receipt,reason=step,executed=False,retry=False)
