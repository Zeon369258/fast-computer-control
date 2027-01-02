# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Local handoffs. No general-purpose desktop writes or external submissions."""
from collections import defaultdict
from native import guard,require

def compare(job):
    # [stable business key, ISO date, currency, signed integer minor units]
    import datetime,re
    require(set(job)=={'kind','left','right'},'compare fields')
    def group(rows):
        require(isinstance(rows,list) and 0<len(rows)<=10000,'rows')
        out=defaultdict(list)
        for i,row in enumerate(rows):
            require(isinstance(row,list) and len(row)==4,'shape')
            key,date,currency,amount=row
            require(type(key) is str and key==key.strip() and 0<len(key)<=128 and key.isprintable()
                    and type(date) is str and datetime.date.fromisoformat(date).isoformat()==date
                    and type(currency) is str and re.fullmatch('[A-Z]{3}',currency)
                    and type(amount) is int and abs(amount)<10**15,'typed fields')
            out[key].append((i,row[1:]))
        return out
    a,b=group(job['left']),group(job['right'])
    counts=dict(equal=0,different=0,duplicate=0,left_only=0,right_only=0)
    issues=[]
    for key in dict.fromkeys([*a,*b]):
        x,y=a[key],b[key]
        if max(len(x),len(y))>1:status='duplicate'
        elif not x:status='right_only'
        elif not y:status='left_only'
        elif x[0][1]==y[0][1]:status='equal'
        else:status='different'
        counts[status]+=1
        if status!='equal' and len(issues)<100:
            issues.append([status,[i for i,_ in x[:10]],[i for i,_ in y[:10]]])
    return dict(route='compare',scope='caller supplied rows only',counts=counts,
                exceptions=issues,truncated=sum(counts.values())-counts['equal']>100 or
                any(len(x)>10 for ds in (a,b) for x in ds.values()))

def capture(job,read,write):
    require(set(job)=={'kind','sources','armed'} and job['armed'] is True and
            isinstance(job['sources'],list) and 1<=len(job['sources'])<=12,'handoff')
    rows=[['Application','Visible label']]
    for src in job['sources']:
        require(type(src) is dict and set(src)=={'app','window','pid','terms'},'source')
        guard()
        value=read(dict(src,kind='app',op='read'))
        rows.append([value['app'],value['text']])
    guard()
    result=write(dict(kind='wps',rows=rows))
    require(result.get('verified') is True and result['cells']==len(rows)*2,'scratch verification')
    return dict(route='uia-to-wps',verified=True,sources=len(rows)-1,cells=result['cells'])
