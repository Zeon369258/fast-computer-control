# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""One desktop session, pinned search and read-only Feishu payment details."""
import time,re
from native import guard,require,api,gui
from apps import policy,run
from desktop import a,u,find,one,pat,COMError
from searchbox import focused_search,fill
from indicator import takeover

def wait(probe,seconds=4):
    end=time.monotonic()+seconds
    while True:
        guard()
        try:
            result=probe()
            if result:return result
        except COMError as exc:
            if exc.hresult not in (-2147220991,-2147417848,-2146233079):raise
        require(time.monotonic()<end,'state not confirmed')
        time.sleep(.045)

def labels(node,cache=True):
    if not cache:return [e.CurrentName for e in find(node,50020) if not e.CurrentIsPassword and e.CurrentName]
    req=a.CreateCacheRequest()
    req.AddProperty(u.UIA_NamePropertyId)
    req.AddProperty(u.UIA_IsPasswordPropertyId)
    xs=node.FindAllBuildCache(4,a.CreatePropertyCondition(u.UIA_ControlTypePropertyId,50020),req)
    require(xs.Length<=2000,'scope too large')
    els=[xs.GetElement(i) for i in range(xs.Length)]
    return [e.CachedName for e in els if not e.CachedIsPassword and e.CachedName]

def summary(lines,title,terms):
    s=''.join(lines)
    if title not in lines or '评论' in s or not all(k in s for k in terms):return
    code=re.search(r'编号[:：]\s*(\d{8,32})(?!\d)',s)
    money=re.search(r'付款金额[:：]\s*([\d,]+\.\d{2})\s*C',s)
    day=re.search(r'处理时间[:：]\s*(\d{4}-\d\d-\d\d \d\d:\d\d)',s)
    require(code and money and day,'incomplete card')
    return code[1],money[1],day[1]

def extract(lines,record,title,terms):
    code,money,day=record
    if len(lines)<4 or not lines[0].endswith(code) or lines[1]!=title:return
    if not all(k in lines for k in ('付款事由','付款金额','付款日期','审批详情','审批记录','附件','全文评论')):return
    idx=lines.index('付款金额')
    reason=''.join(lines[lines.index('付款事由')+1:idx])
    require(lines[idx+1:idx+3]==[money,'CNY'] and all(t in reason for t in terms),'identity mismatch')
    start=lines.index('附件')+1
    files=lines[start:lines.index('审批记录',start)]
    pos=lines.index('全文评论',start)+1
    end=next((i for i in range(pos,len(lines)) if lines[i].startswith('全文评论，可')),None)
    if not end or not files:return
    notes=[x for x in lines[pos:end] if re.search('付款|支付|转账|汇款|回单|打款|汇率',x)]
    return dict(code=code,status=lines[2],date=lines[lines.index('付款日期')+1],
                attachments=files,comment=notes,reason=reason,processed=day,
                amount=int(money.replace(',','').replace('.','')))

def collect(job,memory):
    require(set(job)=={'kind','query','title','terms','count','foreground','armed','tenant'} and
            job['armed'] is True and job['foreground'] is True,'foreground required')
    query,title,terms,count=[job[k] for k in ('query','title','terms','count')]
    require(type(count) is int and 1<=count<=20 and isinstance(title,str) and title.startswith('付款申请')
            and isinstance(terms,list) and 1<=len(terms)<=5 and all(isinstance(k,str) and k.isprintable()
            and k.strip()==k and 1<=len(k)<=64 for k in [query,title,*terms]) and len(query)>=2,'bounded search')
    cfg=policy().get('feishu',{})
    allowed=cfg.get('approval_workflows',[])
    require(any(isinstance(rule,dict) and rule==dict(tenant=job['tenant'],title=title,terms=terms,query=query)
                for rule in allowed),'unapproved account, form or search')
    ids=cfg.get('search_buttons') if 'search_buttons' in cfg else [cfg.get('empty_search_button')]
    require(cfg.get('read') is True and cfg.get('result_cards',True) is True and cfg.get('search_input',True) is True
            and isinstance(ids,list) and ids and all(type(i) is str and i for i in ids),'local search policy')
    bound=run(dict(app='feishu',op='adapt'))
    if not bound.get('bound'):
        def main(pair):
            buttons=find(a.ElementFromHandle(pair[0]),50000)
            return (any(b.CurrentClassName=='AvatarButton' for b in buttons)
                    and any(b.CurrentAutomationId in ids for b in buttons))
        w,process=one([pair for pair in bound.get('windows',[]) if main(pair)])
        bound=run(dict(app='feishu',op='adapt',window=w,pid=process))
    require(bound.get('bound'),'unique window required')
    h,pid=bound['window'],bound['pid']
    pin=dict(app='feishu',window=h,pid=pid)
    keys=[query,*terms]
    stats={'searches':0,'expanded':0,'adjacent':0}
    def root():return a.ElementFromHandle(h)
    def check():
        guard()
        run(dict(pin,op='locate'))
        require(gui.GetForegroundWindow()==h,'focus changed')
    def before():
        ring.yield_to_user(h)
        check()
        require(not any(api.GetAsyncKeyState(i)&32768 for i in (1,2,16,17,18,91,92)),'busy')
    def invoke(node):
        epoch=api.GetLastInputInfo()
        before()
        require(epoch==api.GetLastInputInfo(),'user took over during target check')
        action=pat(node,'Invoke')
        require(node.CurrentIsEnabled and not node.CurrentIsOffscreen,'not visible')
        guard()
        action.Invoke()
    def results():
        check()
        try:return run(dict(pin,op='cards',query=query,terms=terms))
        except ValueError:return None
    def opened():
        v=focused_search(h,pid)
        if v is not None:require(v in ('',query),'preserve existing text')
        return v is not None or results()
    def loaded():
        d=results()
        if not d:return
        records=[summary(c,title,keys) for c in d['cards']]
        records=[r for r in records if r]
        require(len(records)<=count and len(set(r[0] for r in records))==len(records),'review count')
        return (records,d['more']) if d['more'] or len(records)==count else None
    def search():
        start=time.perf_counter()
        if not wait(lambda:(results(),))[0]:
            buttons=wait(lambda:[e for e in find(root(),50000) if e.CurrentAutomationId in ids and
                     e.CurrentName.strip().lower() in ('搜索','search','搜索（ctrl＋k）','search (ctrl+k)')])
            invoke(one(buttons))
            wait(opened)
            # Only refresh an exact, previously verified query; never clear a different edit.
            if not stats['searches'] and focused_search(h,pid)==query and wait(lambda:(results(),))[0]:
                button=one([e for e in find(root(),50000) if e.CurrentName=='清除' and
                            'ud__button' in e.CurrentClassName.split() and not e.CurrentIsOffscreen])
                ancestor=button
                for _ in range(12):
                    if 'serp-search-bar' in ancestor.CurrentClassName.split():break
                    ancestor=a.RawViewWalker.GetParentElement(ancestor)
                else:raise ValueError('clear target')
                require(focused_search(h,pid)==query,'query changed')
                invoke(button)
                wait(lambda:focused_search(h,pid)=='' and not any(
                    'open-search-card' in e.CurrentClassName.split() for e in find(root(),50026)))
            if focused_search(h,pid)=='':
                before()
                fill(h,pid,query,check)
                stats['typed']=True
        records,more=wait(loaded)
        if more:
            before()
            from cards import read_cards
            read_cards(dict(op='more_results',armed=True,query=query),h,check)
            stats['expanded']+=1
            records,more=wait(loaded)
        require(not more and len(records)==count,'review results')
        stats['searches']+=1
        memory.record('search',start)
        return sorted(records)
    def indexed(record):
        check()
        code,money,day=record
        xs=root().FindAll(4,a.CreatePropertyCondition(u.UIA_NamePropertyId,money+' CNY'))
        require(xs.Length<=100,'ambiguous amount')
        pattern=r'(?<![\d.])'+re.escape(money.replace(',',''))+r'(?![\d.])'
        hits=[]
        for i in range(xs.Length):
            el=xs.GetElement(i)
            if el.CurrentIsPassword or el.CurrentControlType!=50020:continue
            for _ in range(6):
                el=a.RawViewWalker.GetParentElement(el)
                if not el:break
                if '_card-wrapper_' in (el.CurrentClassName or ''):
                    lines=labels(el)
                    s=''.join(lines)
                    if title in lines and money+' CNY' in lines and all(t in s for t in keys) and day[:10] in s and re.search(pattern,s.replace(',','')):
                        if not any(a.CompareElements(el,x) for x in hits):hits.append(el)
                    break
        return hits[0] if len(hits)==1 else None
    def row(record,adjacent):
        if adjacent:
            elements={}
            def capture(key,fn):
                node=wait(lambda:(fn(),),1)[0]
                elements[key]=node
                return bool(node)
            ok=memory.read('locate',dict(index=lambda:capture('index',lambda:indexed(record)),
                       scan=lambda:capture('scan',lambda:scan(record,True))),lambda v:type(v) is bool)
            if not ok:return None
            nodes=list(elements.values())
            require(len(nodes)==1 or a.CompareElements(*nodes),'different candidates')
            return nodes[0]
        return wait(lambda:(scan(record,False),),1)[0]
    def scan(record,adjacent):
        check()
        code,money,day=record
        matches=[]
        for el in find(root(),50026):
            css=el.CurrentClassName or ''
            if adjacent:
                if '_card-wrapper_' not in css:continue
            elif 'open-search-card' not in css.split():continue
            lines=labels(el)
            if adjacent:
                s=''.join(lines)
                if title in lines and money+' CNY' in lines and all(t in s for t in keys) and day[:10] in s and re.search(
                        r'(?<![\d.])'+re.escape(money.replace(',',''))+r'(?![\d.])',s.replace(',','')):
                    matches.append(el)
            elif summary(lines,title,keys)==record:matches.append(el)
        return matches[0] if len(matches)==1 else None
    def detail(record):
        check()
        xs=root().FindAll(4,a.CreatePropertyCondition(u.UIA_NamePropertyId,'编号：'+record[0]))
        hits=[xs.GetElement(i) for i in range(xs.Length)]
        hits=[e for e in hits if not e.CurrentIsPassword and e.CurrentControlType==50020]
        if not hits:return
        t=one(hits)
        for _ in range(16):
            t=a.RawViewWalker.GetParentElement(t)
            if not t or t.CurrentNativeWindowHandle==h:break
            if 'ud__layout' not in (t.CurrentClassName or '').split():continue
            d=extract(labels(t),record,title,keys)
            if not d:return
            return memory.read('detail',{'cached':lambda:extract(labels(t),record,title,keys),
                                         'direct':lambda:extract(labels(t,False),record,title,keys)},lambda x:x==d)
    with takeover() as ring:
        ring.yield_to_user(None)
        if gui.IsIconic(h):run(dict(pin,op='restore',armed=True))
        run(dict(pin,op='locate'))
        if gui.GetForegroundWindow()!=h:
            guard()
            try:gui.SetForegroundWindow(h)
            except api.error:pass
            if gui.GetForegroundWindow()!=h:
                target=one([e for e in find(root(),50000) if e.CurrentClassName=='AvatarButton' and
                            e.CurrentIsEnabled and not e.CurrentIsOffscreen])
                guard()
                target.SetFocus()
                wait(lambda:gui.GetForegroundWindow()==h,1)
        tenant=job['tenant']
        require(type(tenant) is str and 3<=len(tenant)<=100 and tenant.isprintable(),'tenant required')
        def profile():
            return [x for x in find(root(),50000) if x.CurrentClassName=='AvatarButton' and not x.CurrentIsOffscreen]
        if profile():
            invoke(one(profile()))
        def verified():
            check()
            return not profile() and tenant in labels(root())
        wait(verified,4)
        before()
        require(verified(),'tenant changed')
        gui.PostMessage(h,0x100,27,0x10001)
        gui.PostMessage(h,0x101,27,0x10001)
        wait(profile,2)
        records=search()
        details=[]
        # Previous successful neighbor reads let us try the local list before reopening search.
        for i,record in enumerate(reversed(records)):
            start=time.perf_counter()
            near=i>0 and 'adjacent' in memory.previous
            el=row(record,near) if not i or near else None
            if i and el is None:
                require(search()==records,'search changed')
                near=False
                el=row(record,False)
            require(el is not None,'card not unique')
            if el.CurrentIsOffscreen:
                before()
                pat(el,'ScrollItem').ScrollIntoView()
                wait(lambda:not el.CurrentIsOffscreen)
            confirmed=row(record,near)
            require(confirmed and a.CompareElements(el,confirmed),'card changed')
            require(gui.GetForegroundWindow()==h,'focus')
            memory.record("locate_card",start)
            opening=time.perf_counter()
            invoke(confirmed)
            d=wait(lambda:detail(record),5)
            check()
            memory.record("render",opening)
            details.append(d)
            if near:stats['adjacent']+=1
            memory.record('open_detail',start)
            if i+1<len(records) and not memory.previous:
                probe=time.perf_counter()
                if wait(lambda:(row(records[-2-i],True),),2)[0] is not None:memory.record('adjacent',probe)
        stats['pauses']=ring.pauses
        check()
    return dict(verified=True,route='feishu-approvals',details=details,stats=stats)
