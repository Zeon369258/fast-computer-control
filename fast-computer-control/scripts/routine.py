# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Local verified recipes. Never deserialize commands or cache field values."""
import hashlib,json,os,statistics,time,uuid
from pathlib import Path
from native import require,guard

def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()

class Routine:
    def __init__(self,scope,schema):
        require(type(scope) is str and 1<=len(scope.strip())<=120,'local account/workflow scope')
        folder=Path(os.getenv('CODEX_HOME') or Path.home()/'.codex')/'fcc-routines'
        self.scope_id=fingerprint(['080',scope])
        self.key=fingerprint(['080',scope,schema])
        self.path=folder/(self.key+'.json')
        self.new={}
        self.times={}
        self.previous={}
        try:
            d=json.loads(self.path.read_text('utf8'))
            if d['key']==self.key and type(d['samples']) is dict:
                self.previous={k:v[-5:] for k,v in d['samples'].items() if isinstance(v,list)
                               and v and all(type(n) in (int,float) and 0<=n<600000 for n in v)}
        except (OSError,ValueError,TypeError,KeyError):pass
        self.phase='reuse' if self.previous else 'learn'

    def record(self,name,start):
        ms=round((time.perf_counter()-start)*1000,2)
        self.times[name]=round(self.times.get(name,0)+ms,2)
        self.new.setdefault(name,[]).append(ms)

    def read(self,stage,choices,validate):
        """Only pure, equivalent, scoped readers. Never benchmark a write."""
        keys=[stage+'.'+k for k in choices]
        history={k:self.previous.get(k,[])+self.new.get(k,[]) for k in keys}
        known=all(history.values())
        order=sorted(choices,key=lambda k:statistics.median(history[stage+'.'+k][-5:]) if history[stage+'.'+k] else -1)
        answer=None
        for name in order:
            guard()
            start=time.perf_counter()
            value=choices[name]()
            require(validate(value),'invalid live evidence')
            if answer is not None:require(answer==value,'reader mismatch')
            answer=value
            tag=stage+'.'+name
            self.record(tag,start)
            if known and self.new[tag][-1]<=max(50,3*statistics.median(history[tag][-5:])):break
        return answer

    def commit(self,steps):
        guard()
        samples=dict(self.previous)
        for k,v in self.new.items():samples[k]=(samples.get(k,[])+v)[-5:]
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.path.with_suffix('.'+uuid.uuid4().hex+'.tmp')
        tmp.write_text(json.dumps(dict(key=self.key,scope_id=self.scope_id,steps=steps,samples=samples)),'utf8')
        os.replace(tmp,self.path)
        return dict(phase=self.phase,ms=self.times)

def workflow(job,perform):
    from catalog import alias,CATALOG
    scope=job['scope']
    mode=job.get('op','run')
    if mode=='recall':
        require(set(job)=={'kind','op','scope'},'scope only')
        r=Routine(scope,[])
        found=[]
        for f in r.path.parent.glob('*.json'):
            try:
                d=json.loads(f.read_text('utf8'))
                if d.get('scope_id')==r.scope_id and d['key']==f.stem==fingerprint(['080',scope,d['steps']]):
                    found.append(dict(recipe=f.stem,steps=[s[0] for s in d['steps']]))
            except (OSError,TypeError,AttributeError,IndexError,ValueError,KeyError):continue
        return dict(route='workflow-list',recipes=found)
    if mode=='reuse':
        require(set(job)=={'kind','scope','op','recipe','inputs'},'fresh inputs required')
        key=job['recipe']
        require(type(key) is str and len(key)==64 and all(c in '0123456789abcdef' for c in key),'recipe id')
        file=Routine(scope,[]).path.with_name(key+'.json')
        stored=json.loads(file.read_text('utf8'))
        template=stored['steps']
        require(stored['key']==key==fingerprint(['080',scope,template]) and type(job['inputs']) is list
                and 1<=len(template)==len(job['inputs'])<=32,'account or template changed')
        steps=[]
        for block,values in zip(template,job['inputs']):
            require(type(values) is dict and not set(values)&{'kind','app','op'},'data only')
            s=dict(values,kind=block[0])
            if s['kind']=='app':s.update(app=block[1],op=block[2])
            steps.append(s)
    else:
        require(set(job)=={'kind','scope','steps'},'workflow fields')
        steps=job['steps']
    require(type(steps) is list and 1<=len(steps)<=32,'steps')
    plan=[]
    for s in steps:
        kind=s['kind']
        require(kind in ('app','ledger','reconcile','wps','workbook','approvals','ledger_sheet'),'approved step')
        if kind=='app':
            require(s['op'] in ('match','read','cards','tabs','field','survey','messages','pending','initiated','handled','instance')
                    and not s.get('foreground'),'read step')
            if s['op'] in ('messages','pending','initiated','handled','instance'):s=dict(s,foreground=False)
            name=alias(s['app'])
            require(name in CATALOG,'app')
            plan.append([kind,name,s['op'],sorted(map(fingerprint,s.keys()))])
        elif kind=='approvals':
            plan.append([kind,fingerprint([s['tenant'],s['title'],s['terms'],s['query']])])
        else:plan.append([kind,sorted(map(fingerprint,s.keys()))])
    require(sum(s['kind']=='approvals' for s in steps)<=1,'one foreground session')
    require(all(s['kind'] not in ('wps','workbook','ledger_sheet') for s in steps[:-1]),'output must be last')
    run=Routine(job['scope'],plan)
    if mode=='reuse':require(run.key==key and run.previous,'invalid or stale recipe')
    results=[]
    for i,s in enumerate(steps):
        guard()
        start=time.perf_counter()
        if s['kind']=='ledger_sheet':
            require(i>0 and steps[i-1]['kind']=='ledger' and set(s)=={'kind','armed','export'}
                    and s['armed'] is True and type(s['export']) is bool,'ledger output')
            result=results[-1]
            source=steps[i-1]
            rows=[['Item','Amount in minor units','Currency'],
                  ['Charges',result['charged'],source['currency']],
                  ['Claims',result['claimed'],source['base']],
                  ['Estimated',result['estimate'],source['base']],
                  ['Estimate less claims',result['difference'],source['base']]]
            value=perform(dict(kind='workbook',armed=True,export=s['export'],sheets=[dict(name='Check',rows=rows)]))
        elif s['kind']=='approvals':
            from approvals import collect
            value=collect(s,run)
        else:
            if s.get('op') in ('messages','pending','initiated','handled','instance'):s=dict(s,foreground=False)
            value=perform(s)
        require(isinstance(value,dict) and value.get('executed',True) and value.get('verified',True)
                and value.get('matched',True) and not value.get('reason'),'unverified step')
        if s['kind']=='app':
            require(value.get('bound',True) and value.get('cards',True),'empty client result')
            if 'data' in value:
                require(not any(value['data'].get(k)==[] for k in ('messages','tasks','instances')),'empty API result')
        results.append(value)
        run.record('step'+str(i),start)
    return dict(route='workflow',verified=True,recipe=run.key,results=results,memory=run.commit(plan))
