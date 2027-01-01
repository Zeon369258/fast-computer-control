# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""In-process, verified latency selection. Only time reversible operations."""
import time,statistics,re,os,json,subprocess,sys,tomllib
from pathlib import Path
from urllib.parse import urlsplit
from native import require,guard
from contextlib import ExitStack
from collections import defaultdict
samples=defaultdict(list)
def timed(key,route,fn):
    guard()
    start=time.perf_counter()
    val=fn()
    ms=round((time.perf_counter()-start)*1000,2)
    scores=samples[key,route]
    scores.append(ms)
    del scores[:-9]
    return dict(route=route,ms=ms,result=val)
def choose(key,routes,compare=False):
    def score(name):
        xs=samples[key,name]
        return statistics.median(xs) if xs else float('inf')
    results=[]
    if compare:
        for name,fn in routes.items():results.append(timed(key,name,fn))
        require(all(x['result']==results[0]['result'] for x in results),'route mismatch')
    name=min(routes,key=score)
    winner=timed(key,name,routes[name])
    if compare:require(winner['result']==results[0]['result'],'verification drift')
    winner['medians_ms']={k:score(k) for k in routes if samples[key,k]}
    winner['comparison']={x['route']:x['ms'] for x in results}
    return winner
class Public:
    def __init__(self,resources,config=None):
        self.resources=resources
        self.browser=None
        self.http=None
        config=config or {}
        self.home=config.get("origin") or os.getenv("FCC_PUBLIC_ORIGIN","").rstrip("/")
        u=urlsplit(self.home)
        require(u.scheme=="https" and u.hostname and re.fullmatch(r"[a-z0-9.-]+",u.hostname) and self.home=="https://"+u.hostname,"configure HTTPS origin")
        self.host=u.hostname
        self.paths=set(config.get("paths",os.getenv("FCC_PUBLIC_PATHS","/").split(",")))
        self.title=config.get("title") or os.getenv("FCC_TITLE_CONTAINS","").strip()
        require(self.title,"configure title check")
    def path(self,path):
        require(path in self.paths and re.fullmatch(r"/[a-zA-Z0-9/_-]*",path) and "//" not in path,"outside public scope")
        return self.home+path
    def direct(self,path):
        from html.parser import HTMLParser
        import http.client
        class Heading(HTMLParser):
            def __init__(self):
                super().__init__()
                self.field=''
                self.values={'title':'','h1':''}
            def handle_starttag(self,tag,attrs):
                if tag in self.values:self.field=tag
            def handle_endtag(self,tag):
                if tag==self.field:self.field=''
            def handle_data(self,data):
                if self.field:self.values[self.field]+=data
        self.path(path)
        if not self.http:
            self.http=http.client.HTTPSConnection(self.host,timeout=9)
            self.resources.callback(self.http.close)
        self.http.request('GET',path,headers={'Accept':'text/html','Accept-Encoding':'gzip, identity'})
        r=self.http.getresponse()
        body=r.read(4*1024*1024)
        require(r.status==200 and 'text/html' in r.getheader('Content-Type','') and len(body)<4194304,'web response')
        encoding=r.getheader('Content-Encoding','identity').lower()
        require(encoding in ('identity','gzip'),'encoding')
        if encoding=='gzip':
            import io,gzip
            with gzip.GzipFile(fileobj=io.BytesIO(body)) as f:body=f.read(4194304)
            require(len(body)<4194304,'large page')
        h=Heading()
        h.feed(body.decode('utf-8'))
        return self.validate(h.values)
    def validate(self,v):
        v={k:re.sub(r'\s+',' ',val).strip() for k,val in v.items()}
        require(v['h1'] and self.title.casefold() in v['title'].casefold(),'unexpected public page')
        return v
    def navigate(self,path,click=False):
        from playwright.sync_api import sync_playwright
        dest=self.path(path)
        if not self.browser:
            pw=self.resources.enter_context(sync_playwright())
            self.browser=pw.chromium.launch(channel='chrome')
            self.resources.callback(self.browser.close)
            self.page=self.browser.new_page(service_workers='block',accept_downloads=False,java_script_enabled=False)
            self.page.set_default_timeout(9500)
            def scoped(route):
                req=route.request
                if req.method!='GET' or req.resource_type!='document' or req.url not in self.allowed:
                    return route.abort()
                response=route.fetch(max_redirects=0,timeout=8500)
                if response.status!=200:return route.abort()
                route.fulfill(response=response)
            self.page.context.route('**/*',scoped)
            self.page.context.route_web_socket('**/*',lambda ws:ws.close())
        self.allowed={dest}
        if click:self.allowed.add(self.path('/'))
        guard()
        page=self.page
        r=page.goto(self.home+'/' if click else dest,wait_until='domcontentloaded')
        require(r and r.status==200,'status')
        if click:
            guard()
            require(path!='/' and page.url==self.home+'/','bad source')
            page.locator('a[href="'+path+'"]:visible').first.click()
            page.wait_for_url(dest,wait_until='domcontentloaded')
        h=page.locator('h1').first
        h.wait_for(state='visible')
        require(page.url==dest,'unexpected redirect')
        return self.validate(dict(title=page.title(),h1=h.text_content()))
    def run(self,job):
        path=job.get('path','/products')
        if job.get('links'):
            require(not job.get('click') and not job.get('compare'),'one mode')
            def links():
                result=self.navigate(path)
                hrefs=self.page.locator('a[href]').evaluate_all('(a)=>a.map(x=>x.href)')
                require(self.page.url==self.path(path),'changed')
                result['links']=sorted({self.path(x) for x in self.paths}.intersection(hrefs))
                return result
            return timed('links','playwright_links',links)
        if job.get('click'):return timed('navigation','playwright_click',lambda:self.navigate(path,True))
        key=self.home+path
        routes={'https':lambda:self.direct(path),'playwright':lambda:self.navigate(path)}
        if job.get('compare'):return choose(key,routes,True)
        def safe_read():
            try:return self.direct(path)
            except (TimeoutError,ConnectionError):
                if self.http:self.http.close()
                raise RetryRead()
        routes['https']=safe_read
        try:return choose(key,routes)
        except RetryRead:
            return dict(timed(key,'playwright',routes['playwright']),fallback='https_connection')

class RetryRead(Exception):pass

def erp(job):
    from desktop import Inventory
    sku=job.get('sku')
    summary=job.get('summary',False)
    require((summary is True and sku is None) or (not summary and isinstance(sku,str) and 0<len(sku)<80 and sku.isprintable()),'scope')
    return timed('inventory','erp321_visible',lambda:Inventory().read(sku,summary))

def run(job,resources,state):
    kind=job['kind']
    if kind in ('site','web'):
        url=job.get('url')
        origin=os.getenv('FCC_PUBLIC_ORIGIN','').rstrip('/')
        config=None
        if url is not None or kind=='web':
            u=urlsplit(url)
            host='https://'+u.netloc
            path=u.path or '/'
            require(host+path==url or (url==host and path=='/'),'exact HTTPS URL')
            require(job.get('path',path)==path,'path mismatch')
            if host!=origin:
                config=json.loads(os.getenv('FCC_SITES','{}'))[host]
                require(config['paths'] and config['title'],'site config')
                config=dict(config,origin=host)
            origin=host
            job=dict(job,path=path)
        key=('site',origin)
        if key not in state:state[key]=Public(resources,config)
        return state[key].run(job)
    if kind=='inventory':return erp(job)
    if kind=='wechat':
        from wx import run_search
        return run_search(job)
    if kind in ('remote_view','remote_scroll'):
        from remote import guarded_scroll
        return guarded_scroll(job,state)
    if kind=='remote_check':
        from remote import verify_remote
        require(job.get('armed') is True,'explicit remote test only')
        return timed('remote','todesk_scan',lambda:verify_remote(job['machine']))
    raise ValueError('unsupported operation')
