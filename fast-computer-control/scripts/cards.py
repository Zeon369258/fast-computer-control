# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Search results only. Never invoke a result or an approval action."""
from native import guard,require
from desktop import a,pat,one,find,wait_for
from apps import matches

def read_cards(job,h,check):
    query=job.get('query')
    require(isinstance(query,str) and query.strip()==query and 2<=len(query)<=64,'search scope')
    def scope():
        check()
        candidates=[]
        for item in find(a.ElementFromHandle(h),50026):
            if 'editor-kit-container' not in item.CurrentClassName.split() or item.CurrentIsPassword or item.CurrentIsOffscreen:continue
            parent=item
            for _ in range(8):
                parent=a.RawViewWalker.GetParentElement(parent)
                if not parent:break
                if 'serp-container' in (parent.CurrentClassName or '').split() and not parent.CurrentIsOffscreen:
                    candidates.append((parent,item))
                    break
        modal,search=one(candidates)
        require(pat(search,'Text').DocumentRange.GetText(128).strip('\r\n\u200b')==query,'query changed')
        return modal
    def footer(root):
        return [n for n in find(root,50020) if n.CurrentName=='在 审批 中搜索更多']
    root=scope()
    if job['op']=='more_results':
        require(job.get('armed') is True,'navigation')
        label=one(footer(root))
        parent=a.RawViewWalker.GetParentElement(a.RawViewWalker.GetParentElement(label))
        require(parent.CurrentClassName=='section-item-footer' and parent.CurrentIsEnabled,'not a search footer')
        require(len(find(parent,50020))<=2,'unexpected button')
        check()
        guard()
        pat(parent,'Invoke').Invoke()
        wait_for(lambda:not footer(scope()),4)
        return dict(verified=True)
    terms=job.get('terms')
    require(isinstance(terms,list) and 1<=len(terms)<=6 and all(type(t) is str and 1<=len(t.strip())<=80 for t in terms),'terms')
    cards=[]
    for row in find(root,50026):
        if 'open-search-card' not in row.CurrentClassName.split():continue
        texts=[el.CurrentName for el in find(row,50020) if not el.CurrentIsPassword]
        if not texts:continue
        body=''.join(texts)
        if query in body and matches(body,terms):
            require(len(cards)<40 and len(body)<=2048,'narrow query')
            cards.append(texts)
    scope()
    return dict(cards=cards,scope='loaded search cards only',more=bool(footer(root)))
