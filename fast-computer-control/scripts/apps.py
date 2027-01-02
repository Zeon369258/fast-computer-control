# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Scoped Windows UI Automation. No foreground activation or keyboard input."""
import json, os, re
from pathlib import Path
from native import require, guard

from catalog import alias

def policy():
    root=Path(os.getenv('CODEX_HOME') or Path.home()/'.codex')
    file=root/'fcc-apps.json'
    if not file.is_file():
        return {}
    data=json.loads(file.read_text('utf-8-sig'))
    require(isinstance(data,dict),'app policy')
    return data

def matches(text, terms):
    # A partial number must not match a different amount or identifier.
    def hit(term):
        left=r'(?<![0-9.,])' if term[0].isdigit() else ''
        right=r'(?![0-9]|[.,][0-9])' if term[-1].isdigit() else ''
        return re.search(left+re.escape(term)+right,text) is not None
    return all(hit(t) for t in terms)

def run(job):
    import win32gui as g, win32process as wp, win32api as api
    from desktop import a,u,pat,one
    name=alias(job['app'])
    cfg=policy().get(name)
    if cfg is None and job.get('op')=='adapt':
        from catalog import describe
        info=describe(dict(kind='catalog',app=name))
        return dict(info,state='not_configured',bound=False)
    require(isinstance(cfg,dict),'app not configured')
    path=Path(cfg['exe'])
    require(path.is_absolute() and path.drive[1:]==':' and path.suffix.lower()=='.exe'
            and path.is_file() and path.resolve()==path,'app path')
    op=job.get('op','locate')
    base={'kind','op','app'}
    keys={'cards':{'query','terms'},'more_results':{'query','armed'},'query':{'armed','before','value'},'adapt':set(),'restore':{'armed'},'open_search':{'armed'},'position':{'control_id'},'scroll':{'control_id','before','direction','armed'},'survey':set(),'field':{'control_id'},'search':{'control_id','before','value','armed'},'locate':set(),'tabs':set(),'match':{'terms'},'read':{'terms'},'tab':{'target','armed','window','pid','before'}}
    require(op in keys and set(job)<=base|keys[op]|{'window','pid'} and
            ('window' in job)==('pid' in job),'app request')
    def identity(h):
        # An IME toolbar can share the application PID, even as a top-level window.
        if name=='feishu' and g.GetClassName(h)=='QQPinyinStatusWndTSF':return None
        if not g.IsWindowVisible(h) or (g.IsIconic(h) and op not in ("adapt","restore")) or g.GetAncestor(h,2)!=h:
            return None
        pid=wp.GetWindowThreadProcessId(h)[1]
        handle=api.OpenProcess(0x1000,False,pid)
        try:
            if Path(wp.GetModuleFileNameEx(handle,0))==path:
                return (h,pid)
        finally:
            handle.Close()
    def check():
        guard()
        require(identity(h)==(h,pid),'changed window')
    if 'window' in job:
        h,pid=job['window'],job['pid']
        require(type(h)==type(pid)==int and h>0 and pid>0,'window')
    else:
        found=[]
        def collect(hwnd,_):
            try:
                pair=identity(hwnd)
                if pair:found.append(pair)
            except (api.error,ValueError,OSError):
                pass
            return True
        g.EnumWindows(collect,None)
        if len(found)!=1:
            require(op in ('locate','adapt'),'ambiguous window')
            return dict(route='uia',app=name,windows=found,bound=False,executed=False,state='ambiguous' if found else 'not_visible')
        h,pid=found[0]
    check()
    result=dict(route='uia',app=name,window=h,pid=pid,bound=True)
    if op=='adapt':
        if g.IsIconic(h):
            return dict(result,state='minimized',executed=False)
        status=run(dict(kind='app',app=name,op='survey',window=h,pid=pid))
        counts=status['visible_controls']
        check()
        search_open=False
        if name=='feishu' and cfg.get('search_buttons') and g.GetForegroundWindow()==h:
            from searchbox import focused_search
            search_open=focused_search(h,pid)==''
        return dict(status,state='ready' if counts else 'no_controls',
                    candidates=[k for k,v in [('match',counts.get('text') or counts.get('button')),
                        ('tabs',cfg.get('tabs') and counts.get('tab')),
                        ('field',cfg.get('field_ids') and counts.get('edit')),
                        ('search',cfg.get('search_ids') and counts.get('edit')),
                        ('query',search_open and cfg.get('search_input') is True),('open_search',not search_open and cfg.get('search_buttons') and counts.get('button'))] if v])
    if op in ('cards','more_results'):
        from cards import read_cards
        require('window' in job and name=='feishu' and cfg.get('read') is True and (cfg.get('result_cards',True) is True if op=='cards' else cfg.get('search_buttons') and cfg.get('result_cards') is True),'search scope')
        return dict(result,**read_cards(job,h,check))
    if op=='query':
        from searchbox import fill
        require(name=='feishu' and cfg.get('search_buttons') and cfg.get('search_input') is True and 'window' in job and job.get('armed') is True and job.get('before')=='','scope')
        fill(h,pid,job['value'],check)
        return dict(result,verified=True,submitted=False)
    if op in ('restore','open_search'):
        from desktop import find,wait_for
        require('window' in job and job.get('armed') is True,'explicit window')
        require(not any(api.GetAsyncKeyState(k)&32768 for k in (1,2,16,17,18,91,92)),'busy')
        if op=='restore':
            require(g.IsIconic(h),'already visible')
            check()
            g.ShowWindow(h,4)
            wait_for(lambda:not g.IsIconic(h) and g.IsWindowVisible(h))
            check()
            return dict(result,verified=True)
        ids=cfg.get('search_buttons')
        require(isinstance(ids,list) and ids,'search disabled')
        def edits():
            check()
            return [e for e in find(a.ElementFromHandle(h),50004)
                    if not e.CurrentIsOffscreen and e.CurrentIsEnabled and not e.CurrentIsPassword]
        button=one([e for e in find(a.ElementFromHandle(h),50000)
                    if not e.CurrentIsOffscreen and e.CurrentIsEnabled and e.CurrentAutomationId in ids
                    and e.CurrentName.strip().lower() in ('搜索','search','搜索（ctrl＋k）','search (ctrl+k)')])
        require(not edits(),'existing editor')
        check()
        guard()
        pat(button,'Invoke').Invoke()
        from searchbox import focused_search
        wait_for(lambda:(name=='feishu' and focused_search(h,pid)=='') or len(edits())==1,3)
        return dict(result,verified=True)
    if op=='locate':return result
    if op=='survey':
        cache=a.CreateCacheRequest()
        for prop in (u.UIA_ControlTypePropertyId,u.UIA_IsOffscreenPropertyId,u.UIA_IsPasswordPropertyId):
            cache.AddProperty(prop)
        items=a.ElementFromHandle(h).FindAllBuildCache(4,a.CreateTrueCondition(),cache)
        require(items.Length<=12000,'narrow scope')
        types={50000:'button',50004:'edit',50007:'listItem',50019:'tab',50020:'text',
               50025:'custom',50029:'cell',50030:'document',50036:'table'}
        counts={}
        for i in range(items.Length):
            x=items.GetElement(i)
            if x.CachedIsOffscreen or x.CachedIsPassword:continue
            key=types.get(x.CachedControlType)
            if key:counts[key]=counts.get(key,0)+1
        check()
        return dict(result,visible_controls=counts)
    if op in ('scroll','position'):
        from desktop import find
        cid=job.get('control_id')
        allowed=cfg.get('scroll_ids')
        direction=job.get('direction')
        require('window' in job and (op=='position' or job.get('armed') is True) and isinstance(allowed,list)
                and isinstance(cid,str) and cid.strip() and cid in allowed
                and (op=='position' or direction in ('up','down')),'scroll scope')
        def container():
            check()
            return pat(one([x for x in find(a.ElementFromHandle(h)) if not x.CurrentIsOffscreen
                        and not x.CurrentIsPassword and x.CurrentIsEnabled and x.CurrentAutomationId==cid]),'Scroll')
        region=container()
        start=region.CurrentVerticalScrollPercent
        if op=='position':
            require(region.CurrentVerticallyScrollable and 0<=start<=100,'not scrollable')
            check()
            return dict(result,position=str(start))
        require(region.CurrentVerticallyScrollable and str(start)==job.get('before')
                and (0<=start<100 if direction=='down' else 0<start<=100),'scroll state')
        check()
        require(g.GetForegroundWindow()==h and not any(api.GetAsyncKeyState(k)&32768
                for k in (1,2,16,17,18,91,92)),'busy')
        guard()
        region.Scroll(2,4 if direction=='down' else 1)
        end=container().CurrentVerticalScrollPercent
        require(0<=end<=100 and (end>start if direction=='down' else end<start),'scroll readback')
        return dict(result,verified=True,position=str(end))
    if op in ('search','field'):
        from desktop import find
        cid=job.get('control_id')
        allowed=cfg.get('search_ids' if op=='search' else 'field_ids')
        require('window' in job and isinstance(allowed,list) and isinstance(cid,str)
                and cid.strip() and cid in allowed,'control not configured')
        def field():
            check()
            edit=one([x for x in find(a.ElementFromHandle(h),50004) if x.CurrentAutomationId==cid
                      and not x.CurrentIsPassword and not x.CurrentIsOffscreen and x.CurrentIsEnabled])
            return pat(edit,'Value')
        target=field()
        if op=='field':
            require(cfg.get('read') is True,'read disabled')
            text=target.CurrentValue
            require(len(text)<=512,'oversized field')
            check()
            return dict(result,text=text)
        value=job.get('value')
        require(job.get('armed') is True and job.get('before')=='' and type(value) is str
                and 0<len(value.strip())<=128 and len(value)<=128 and value.isprintable()
                and not target.CurrentIsReadOnly,'search authorization')
        check()
        require(g.GetForegroundWindow()==h and not any(api.GetAsyncKeyState(k)&32768
                for k in (1,2,16,17,18,91,92)) and target.CurrentValue=='','busy or changed')
        guard()
        target.SetValue(value)
        require(field().CurrentValue==value,'search readback')
        check()
        return dict(result,verified=True,submitted=False)
    def label(v):
        return isinstance(v,str) and 1<=len(v.strip())<=128 and v==v.strip()
    if op=='tabs':
        from desktop import find
        allowed=cfg.get('tabs',[])
        require(isinstance(allowed,list) and 0<len(allowed)<=64,'navigation disabled')
        states={}
        for x in find(a.ElementFromHandle(h),50019):
            if x.CurrentIsOffscreen or x.CurrentIsPassword or not x.CurrentIsEnabled:
                continue
            title=x.CurrentName
            if title in allowed:
                require(title not in states,'duplicate tab')
                states[title]=bool(pat(x,'SelectionItem').CurrentIsSelected)
        check()
        return dict(result,tabs=states)
    if op=='tab':
        require(job.get('armed') is True and 'window' in job and label(job.get('target')) and
                label(job.get('before')) and job['target'] in cfg.get('tabs',[]) and
                isinstance(cfg['tabs'],list) and job['before'] in cfg['tabs'] and job['before']!=job['target'],'tab authorization')
        from desktop import find
        def tab(text):
            check()
            return pat(one([x for x in find(a.ElementFromHandle(h),50019) if not x.CurrentIsOffscreen
                and x.CurrentIsEnabled and not x.CurrentIsPassword and x.CurrentName==text]),'SelectionItem')
        require(g.GetForegroundWindow()==h,'foreground required')
        dest=tab(job['target'])
        require(tab(job['before']).CurrentIsSelected and not dest.CurrentIsSelected,'tab state')
        check()
        require(g.GetForegroundWindow()==h and not any(api.GetAsyncKeyState(k)&32768 for k in (1,2,16,17,18,91,92)),'busy')
        guard()
        dest.Select()
        require(tab(job['target']).CurrentIsSelected and not tab(job['before']).CurrentIsSelected,'tab verification')
        check()
        return dict(result,verified=True)
    terms=job.get('terms')
    require(isinstance(terms,list) and 1<=len(terms)<=8 and all(map(label,terms)),'terms')
    require(op!='read' or cfg.get('read') is True,'read disabled')
    cache=a.CreateCacheRequest()
    for prop in (u.UIA_NamePropertyId,u.UIA_IsPasswordPropertyId,u.UIA_IsOffscreenPropertyId,u.UIA_ControlTypePropertyId):
        cache.AddProperty(prop)
    root=a.ElementFromHandle(h)
    items=root.FindAllBuildCache(4,a.CreateTrueCondition(),cache)
    require(items.Length<=12000,'narrow scope')
    hits=[]
    for i in range(items.Length):
        x=items.GetElement(i)
        if x.CachedIsOffscreen or x.CachedIsPassword or x.CachedControlType not in (50000,50005,50007,50019,50020,50029):
            continue
        text=x.CachedName or ''
        if matches(text,terms):hits.append(text)
    check()
    result.update(count=len(hits),matched=bool(hits))
    if op=='read':
        value=one(hits)
        require(len(value)<=512,'narrow scope')
        result['text']=value
    return result
