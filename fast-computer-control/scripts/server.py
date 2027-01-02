# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""One persistent JSON-RPC MCP session per local client. No listener."""
import sys,os,json,time,traceback
from native import guard,require,edit_batch,url
from contextlib import ExitStack
resources=ExitStack()
live={}
browser=page=sheet=None
def open_local():
    global browser,page
    from urllib.parse import urlsplit
    from playwright.sync_api import sync_playwright
    u=urlsplit(url)
    require(u.scheme=='http' and u.hostname=='127.0.0.1' and not u.username,'loopback only')
    if not browser:
        pw=resources.enter_context(sync_playwright())
        browser=pw.chromium.launch(channel='chrome')
        resources.callback(browser.close)
        page=browser.new_page(service_workers='block',accept_downloads=False)
        page.set_default_timeout(2000)
        page.context.route('**/*',lambda r:r.continue_() if r.request.url==url and r.request.method=='GET' else r.abort())
        page.context.route_web_socket('**/*',lambda ws:ws.close())
    page.goto(url)
    return page.title()
FORM="""({fields,button,expected,url})=>{
 if(location.href!==url)throw Error('scope')
 const one=xs=>{if(xs.length!==1)throw Error('ambiguous');return xs[0]}
 const ready=e=>e && e.checkVisibility({checkOpacity:true,checkVisibilityCSS:true}) && !e.matches(':disabled') && !e.closest('[inert]')
 const labels=Array.from(document.querySelectorAll('label'))
 const pairs=Object.entries(fields).map(([k,v])=>{
 const e=one(labels.filter(l=>l.textContent.trim()===k)).control
 if(!ready(e)||e.tagName!=='INPUT'||e.type!=='text'||e.readOnly||e.value!=='')throw Error('field')
 return [e,v]})
 const b=one(Array.from(document.querySelectorAll('button')).filter(x=>x.innerText.trim()===button))
 const out=one(document.querySelectorAll('output'))
 if(!ready(b)||b.form||!b.isConnected||!ready(out))throw Error('button')
 const observer=new MutationObserver(()=>{})
 observer.observe(out,{childList:true,characterData:true,subtree:true})
 try {
 for(const [e,v] of pairs){
 if(!e.isConnected||!ready(e)||e.value!==''||location.href!==url)throw Error('changed')
 e.focus();if(document.activeElement!==e)throw Error('focus')
 e.value=v;e.dispatchEvent(new InputEvent('input',{bubbles:true,data:v,inputType:'insertText'}))
 e.dispatchEvent(new Event('change',{bubbles:true}))}
 if(!pairs.every(([e,v])=>e.isConnected&&e.value===v)||!ready(b)||b.form||location.href!==url||b.innerText.trim()!==button)throw Error('before check')
 b.click()
 if(!observer.takeRecords().length||!out.isConnected||out.innerText!==expected||location.href!==url||!pairs.every(([e])=>e.value===''))throw Error('verify')
 return 'verified'
 }finally{observer.disconnect()}
}"""
def form(fields,check_button,expected):
    require(page and isinstance(fields,dict) and 0<len(fields)<=32 and all(isinstance(v,str) and len(v)<=500 for v in fields.values()),'fields')
    return page.evaluate(FORM,dict(fields=fields,button=check_button,expected=expected,url=url))

def perform(job):
    global sheet
    guard()
    kind=job.get('kind')
    if not kind:
        inferred=[name for key,name in [('rows','wps'),('actions','desktop'),('fields','form'),('sku','inventory'),('query','wechat'),('path','site')] if key in job]
        require(len(inferred)==1,'ambiguous route')
        kind=inferred[0]
    if kind=='wechat' and 'query' in job:require(isinstance(job['query'],str) and job['query'].isprintable(),'query')
    if kind=='wechat' and job.get('foreground') is not True:
        from background import stop
        return stop('foreground_disabled')
    if kind=='wechat':job={k:v for k,v in job.items() if k!='foreground'}
    if kind=='workflow':
        from routine import workflow
        return workflow(job,perform)
    if kind=='ledger':
        from ledger import ledger
        return ledger(job)
    if kind=='workbook':
        from workbook import build
        return build(job)
    if kind=='catalog':
        from catalog import describe
        return describe(job)
    if kind=='reconcile':
        from bridge import compare
        return compare(job)
    if kind=='capture':
        from bridge import capture
        return capture(job,perform,perform)
    if kind=='app':
        from background import route as background_route
        return background_route(job,perform)
    if kind=='capabilities':
        from apps import policy
        from native import pid
        return dict(version='0.8.0',enabled=sorted(set(os.getenv('FCC_ENABLE','').split(',')) & {'wechat','inventory','inspect','office_online','remote_view','remote_scroll','remote_check'}),
                    apps=sorted(policy()),handoff=['workflow','capture','reconcile','ledger','workbook'],app_ops=['messages','initiated','handled','pending','instance','sessions','scratch','workbook','adapt','restore','open_search','query','cards','more_results','position','scroll','survey','field','search','locate','match','read','tabs','tab'],chrome='existing_tab_host_required',windows_bound=pid>0,web_configured=bool(os.getenv('FCC_SITES') or os.getenv('FCC_PUBLIC_ORIGIN')),wps='requires WPS ET')
    if kind=='chrome':
        # Only the authorized browser host has a tab. Do not fake execution.
        from pathlib import Path
        require(set(job)<={'kind','op','app'} and job.get('op','bind')=='bind','chrome binding only')
        site={}
        if 'app' in job:
            from catalog import CATALOG,alias
            key=alias(job['app'])
            require(CATALOG.get(key,{}).get('hosts'),'no site mapping')
            site={'app':key,'hosts':CATALOG[key]['hosts'],'bind':'siteScope'}
        driver=Path(__file__).with_name('chrome.mjs')
        require(all(driver.with_name(n).is_file() for n in ('catalog.json','sites.mjs','chrome.mjs','history.mjs','workflow.mjs','reports.mjs')),'missing driver')
        return dict(version='0.8.0',route='chrome_host',executed=False,
                    module=driver.as_uri(),repeat='workflow / pickerWorkflow',learning='local verified route medians',requires='existing Chrome tab + documented browser host',
                    **site,operations=['siteScope','readSite','count','read','wait','assert','click','hover','scroll','fill','select','pick','dismiss','upload','workflow','readPages'])
    if kind=='windows':
        from gestures import execute
        return execute(job)
    if kind=='desktop':
        actions=[]
        for a in job['actions']:
            require(not ('source' in a and (a.get('events') or a.get('click'))),'ambiguous')
            op='copy' if 'source' in a else ('input' if a.get('events') else 'directed' if a.get('click') else 'write')
            actions.append(dict(a,op=op))
        return edit_batch(job['target'],actions,job.get('control',101))
    if kind=='form':
        if not page: open_local()
        return form(job['fields'],job['check_button'],job['expected'])
    if kind=='wps':
        from office import Scratch
        if not sheet:
            sheet=Scratch()
            resources.callback(sheet.close)
        require(not job.get('export') or bool(os.getenv('FCC_EXPORT_DIR')),'export disabled')
        result=sheet.write(job['rows'])
        if job.get('export') is True: result['file']=sheet.export()
        return result
    if kind=='status':
        return dict(pid=os.getpid(),browser=bool(browser),wps=bool(sheet),version='0.8.0')
    if kind in ("wechat","inventory","remote_view","remote_scroll","remote_check","office_online","inspect"):
        require(kind in os.getenv("FCC_ENABLE","").split(","),"adapter disabled")
    if kind in ('web','site','inventory','wechat','remote_check','remote_view','remote_scroll'):
        from accelerate import run
        return run(dict(job,kind=kind),resources,live)
    from routes import route
    return route(job)
S={'type':'string'}
O={'type':'object'}
A={'type':'array','items':O}
def tool(name,desc,props,required):
    return dict(name=name,description=desc,inputSchema=dict(type='object',properties=props,required=required,additionalProperties=False))
tools=[tool('auto','Use kind=workflow + stable local scope + steps for repeatable verified business jobs. Include fresh inputs every run. See WORKFLOW.md. Default background routing. Empty unfiltered Feishu searches can use an authorized client search with an orange indicator and Esc stop. foreground=false forces API only. Client matches are candidates only. Feishu app op messages, initiated, handled or pending + query, instance + code use user API. WPS scratch + rows uses COM. Excel/Word/PowerPoint sessions: execute returned host MCP tool before reporting success. Never enable foreground without permission. catalog + app for desktop/social routes. app adapt discovers live controls. Feishu cards reads a verified search; ledger compares amounts and workbook verifies WPS sheets. app survey counts controls, field and search require allowed IDs. capture + armed + sources reads pinned labels into WPS scratch. reconcile compares supplied left/right rows [key, ISO date, currency, integer minor units]. For Windows apps including Feishu (飞书) use kind=app + app + op=adapt, then match or read with terms, window and pid. Use tabs to check allowed tabs before tab. Only configured apps. For existing Chrome, use kind=chrome first: returns a host module, not execution. Use the Skill to run that module on a verified live tab, including authenticated pickers and approved uploads. Never report a binding as success. Use jobs with kind=office_online + machine (ToDesk status), inspect + app (catalog executable window count), wps + rows (scratch readback), web + url (approved title/H1 and optional links), windows + target + op (bound EDIT), capabilities (configuration). query=Weixin local search only, sku=visible ERP inventory, path=configured public site, compare=true for reversible speed tests. remote_check requires an armed WPS test window and machine. Infer route from rows (WPS), fields (local test form), actions (pinned EDIT) or explicit kind. Desktop accepts before, value and optional source, events or click. Reuses one session. No external submissions.',{'jobs':{'type':'array','minItems':1,'maxItems':64,'items':{'type':'object','properties':{'kind':{'enum':['workflow','status','capabilities','catalog','capture','reconcile','ledger','workbook','app','chrome','windows','web','desktop','form','wps','inspect','office_online','sku','site','inventory','wechat','remote_check','remote_view','remote_scroll']},'url':S,'links':{'type':'boolean'},'op':S,'scope':S,'steps':A,'inputs':A,'recipe':S,'workspace':S,'warehouse':{'type':'integer'},'foreground':{'type':'boolean'},'since':S,'until':S,'code':S,'cursor':S,'point':{'type':'array','items':{'type':'integer'}},'end':{'type':'array','items':{'type':'integer'}},'key':S,'before':S,'value':S,'query':S,'sku':S,'summary':{'type':'boolean'},'path':S,'click':{'type':'boolean'},'compare':{'type':'boolean'},'machine':S,'token':S,'direction':{'enum':['up','down']},'armed':{'type':'boolean'},'app':S,'group':S,'control_id':S,'currency':S,'base':S,'rate':S,'sheets':A,'sources':A,'left':{'type':'array','items':{'type':'array'}},'right':{'type':'array','items':{'type':'array'}},'window':{'type':'integer'},'pid':{'type':'integer'},'terms':{'type':'array','items':S},'export':{'type':'boolean'},'target':S,'control':{'type':'integer'},'actions':A,'fields':O,'check_button':S,'expected':S,'rows':{'type':'array','items':{'type':'array'}}}}}},['jobs']),
tool('open_local','Open the preconfigured local test page.',{},[]),
tool('form','Fill empty local text fields, check and verify reset.',{'fields':O,'check_button':S,'expected':S},['fields','check_button','expected']),
tool('edit_batch','Guarded Win32 EDIT copy/write/input. Steps require op, before and value.',{'actions':A,'control':{'type':'integer'},'target':S},['actions','target'])]
# Only verified shapes, never payloads or credential material.
patterns={}
def prepare(job,kind):
    if kind=='inferred' and 'rows' in job:kind='wps'
    if kind=='wps':
        rows=job['rows']
        key=(kind,len(rows),len(rows[0]),bool(job.get('export')))
        if key in patterns:
            guard()
            require(sheet and sheet.owned(),'scratch changed')
        route='com-range' if sheet and sheet.shape==key[1:3] else 'com'
    elif kind in ('web','site','inventory','inspect','office_online','desktop','windows','wechat'):
        key=(kind,bool(job.get('click')),bool(job.get('links')),tuple(sorted(job)))
        route={'web':'https','site':'https','inventory':'visible','inspect':'EnumWindows',
               'office_online':'cli','desktop':'win32','windows':'win32','wechat':'uia'}[kind]
        if key in patterns:guard()
    else:return None,{}
    n=patterns.get(key,0)
    return key,dict(phase='learn' if not n else 'replan' if n==1 else 'reuse',
                    sequence=n+1,preferred=route)

def needs_indicator(job):
    from background import INTERACTIVE
    kind=job.get('kind')
    from native import pid
    if (kind in ('desktop','windows') or (not kind and 'actions' in job)) and not pid:return False
    if kind in ('remote_check','remote_scroll') and kind not in os.getenv('FCC_ENABLE','').split(','):return False
    if kind=='app':return job.get('op') in INTERACTIVE and job.get('foreground') is True
    if kind=='wechat' or (not kind and 'query' in job):return job.get('foreground') is True
    return (kind in ('desktop','remote_check','remote_scroll') or
            (kind=='windows' and job.get('op')!='locate') or (not kind and 'actions' in job))

def auto(jobs):
    # Consecutive authorized actions on one pinned app share one orange border.
    if isinstance(jobs,list) and 1<len(jobs)<=64 and all(isinstance(j,dict) and j.get('kind','app')=='app'
            and j.get('foreground') is True and j.get('window') and j.get('pid')
            and needs_indicator(dict(j,kind='app')) for j in jobs):
        require(len({(j['app'],j['window'],j['pid']) for j in jobs})==1,'different targets')
        from indicator import takeover
        with takeover() as ring:
            return batch(jobs,ring)
    return batch(jobs)

def batch(jobs,ring=None):
    require(isinstance(jobs,list) and 0<len(jobs)<=64,'batch size')
    require(len(jobs)==1 or not any(isinstance(j,dict) and j.get('kind')=='chrome' for j in jobs),'bind separately')
    jobs=[dict(j,kind='app') if isinstance(j,dict) and 'app' in j and 'kind' not in j else j for j in jobs]
    results=[]
    windows={}
    # Only distinct adjacent metadata requests can share one live enumeration.
    for i,job in enumerate(jobs):
        start=time.perf_counter()
        kind=job.get('kind') if isinstance(job,dict) else None
        if kind not in tools[0]['inputSchema']['properties']['jobs']['items']['properties']['kind']['enum']:kind='inferred'
        trace=dict(kind=kind,route=kind,outcome='stop',fallback=None)
        try:
            key,decision=prepare(job,kind)
            trace.update(decision)
            if kind=='inspect' and set(job)=={'kind','app'}:
                guard()
                require('inspect' in os.getenv('FCC_ENABLE','').split(','),'adapter disabled')
                from routes import window_counts
                from catalog import alias,EXES
                if not windows:
                    apps=[]
                    for task in jobs[i:i+3]:
                        if not isinstance(task,dict) or set(task)!={'kind','app'} or task['kind']!='inspect':break
                        name=task['app']
                        if alias(name) not in EXES or name in apps:break
                        apps.append(name)
                    require(apps,'app')
                    windows=window_counts(apps)
                result=windows.pop(job['app'])
                trace['route']='EnumWindows'
            else:
                if ring is not None:
                    ring.yield_to_user(job['window'])
                    result=perform(job)
                elif needs_indicator(job):
                    from indicator import takeover
                    with takeover():result=perform(job)
                else:result=perform(job)
            if isinstance(result,dict):
                trace.update(route=result.get('route',trace['route']),fallback=result.get('fallback'))
            trace['outcome']='ok' if not isinstance(result,dict) or result.get('executed',True) else 'not_executed'
            if key and trace['outcome']=='ok':
                if len(patterns)>=128 and key not in patterns:patterns.pop(next(iter(patterns)))
                patterns[key]=decision['sequence']
            results.append(dict(result,trace=trace) if isinstance(result,dict) else result)
            if isinstance(result,dict) and result.get('reason') and result.get('executed') is False:break
        except Exception as e:
            from indicator import Cancelled
            if isinstance(e,Cancelled):raise RuntimeError(str(e)) from None
            trace['error']=type(e).__name__
            raise RuntimeError(f'job {i}: {type(e).__name__}, stop and verify state; do not replay') from None
        finally:
            trace['ms']=round((time.perf_counter()-start)*1000,2)
            if os.getenv('FCC_LOG_DIR'):
                from pathlib import Path
                try:
                    folder=Path(os.environ['FCC_LOG_DIR'])
                    folder.mkdir(parents=True,exist_ok=True)
                    log=folder/'routes.jsonl'
                    if log.exists() and log.stat().st_size>1048576:log.replace(folder/'routes.previous')
                    with log.open('a',encoding='utf8') as f:
                        print(json.dumps(dict(trace,time=time.time(),pid=os.getpid())),file=f)
                except OSError:pass
    return json.dumps(results,ensure_ascii=False)
handlers=dict(auto=auto,open_local=open_local,form=form,edit_batch=edit_batch)
def dispatch(m):
    method=m['method']
    p=m.get('params',{})
    if method=='initialize':
        ver=p.get('protocolVersion')
        return dict(protocolVersion=ver if ver in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25') else '2025-11-25',capabilities={'tools':{}},serverInfo={'name':'fast-computer-control','version':'0.8.0'})
    if method=='ping': return {}
    if method=='tools/list': return dict(tools=tools)
    if method!='tools/call': raise KeyError()
    name=p['name']
    require(name in handlers,'unknown tool')
    try:
        guard()
        from contextlib import nullcontext
        from control import desktop_control
        args=p.get('arguments',{})
        from background import READS
        from catalog import alias
        def isolated(j):
            return (j.get('kind','app')=='app' and j.get('op') in READS and alias(j.get('app'))=='feishu')
        metadata=name=='auto' and all(isinstance(j,dict) and (isolated(j) or j.get('kind') in
            ('capabilities','catalog','reconcile','chrome','status','office_online')) for j in args.get('jobs',[]))
        with nullcontext() if metadata else desktop_control():
            from native import pid
            if name=='edit_batch' and pid:
                from indicator import takeover
                with takeover():result=handlers[name](**args)
            else:result=handlers[name](**args)
        return dict(content=[dict(type='text',text=result)])
    except Exception as e:
        from indicator import Cancelled
        if isinstance(e,Cancelled):return dict(isError=True,content=[dict(type='text',text=str(e))])
        if os.getenv('FCC_DEBUG')=='1':traceback.print_exc(file=sys.stderr)
        return dict(isError=True,content=[dict(type='text',text=str(e) if type(e) in (ValueError,RuntimeError) else type(e).__name__)])
def serve():
    for line in sys.stdin.buffer:
        reply={'jsonrpc':'2.0','id':None}
        try:
            m=json.loads(line)
            if 'id' not in m: continue
            reply['id']=m['id']
            reply['result']=dispatch(m)
        except Exception as e:
            reply['error']=dict(code=-32601 if isinstance(e,KeyError) else -32602,message='Invalid method or parameters')
        sys.stdout.buffer.write(json.dumps(reply,ensure_ascii=True,separators=(',',':')).encode()+b'\n')
        sys.stdout.buffer.flush()
if __name__=='__main__':
    with resources: serve()
