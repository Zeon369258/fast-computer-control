# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Control totals in minor units. Amount-only candidates never assert settlement."""
from decimal import Decimal,ROUND_HALF_UP
import re
from native import guard,require

def ledger(job):
    require(set(job)=={'kind','left','right','rate','currency','base'},'ledger fields')
    currency,base=job['currency'],job['base']
    require(all(type(c) is str and re.fullmatch('[A-Z]{3}',c) for c in (currency,base))
            and currency!=base,'currency')
    rate=job['rate']
    require(type(rate) is str and re.fullmatch(r'[0-9]{1,6}(?:\.[0-9]{1,10})?',rate)
            and Decimal(rate)>0,'minor-unit rate')
    def records(rows,side):
        require(type(rows) is list and 1<=len(rows)<=10000,'ledger rows')
        seen=set()
        for row in rows:
            require(type(row) is list and len(row)==3,'shape')
            key,amount,reference=row
            require(type(key) is str and 0<len(key)<=120 and key==key.strip() and key not in seen,'key')
            seen.add(key)
            require(type(amount) is int and 0<amount<=10**12,'amount')
            require(reference is None if side=='left' else
                    reference is None or type(reference) is int and 0<reference<=10**12,'reference')
        return rows
    charges=records(job['left'],'left')
    claims=records(job['right'],'right')
    total=sum(r[1] for r in charges)
    claimed=sum(r[1] for r in claims)
    estimate=int((Decimal(total)*Decimal(rate)).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    # Distinct position sets only. Refuse to enumerate large inputs.
    targets={r[2] for r in claims if r[2] is not None}
    groups={t:[] for t in targets}
    if len(charges)<=16 and targets:
        for bits in range(1,1<<len(charges)):
            if bits%256==0:guard()
            idx=[i for i in range(len(charges)) if bits & (1<<i)]
            amount=sum(charges[i][1] for i in idx)
            if amount in groups and len(groups[amount])<2:groups[amount].append(idx)
    used=set()
    summary=[]
    for _,_,target in claims:
        options=groups.get(target,[])
        status=('missing_reference' if target is None else 'over_limit' if len(charges)>16
                else 'no_match' if not options else 'ambiguous' if len(options)>1 else 'candidate')
        group=options[0] if status=='candidate' else []
        summary.append(dict(status=status,indices=group))
    from collections import Counter
    counts=Counter(i for r in summary for i in r['indices'])
    for r in summary:
        if any(counts[i]>1 for i in r['indices']):r['status']='overlap'
        if r['status']=='candidate':used.update(r['indices'])
    return dict(route='ledger',charged=total,claimed=claimed,estimate=estimate,
                difference=estimate-claimed,groups=summary,unassigned=[i for i in range(len(charges)) if i not in used],
                scope='supplied amounts only; no proof of payment')
