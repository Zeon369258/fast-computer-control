# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Fixed read contracts. No shell, generic API calls or hidden input."""
import datetime, json, os, re, subprocess
from pathlib import Path
from catalog import alias
from native import require, guard

DOC='mcp__codex_apps__codex_document_control_list_document_sessions'
READS={'messages','initiated','pending','handled','instance'}
INTERACTIVE={'open_search','query','more_results','restore','search','scroll','tab'}

def stop(reason,**extra):
    return dict({'route':'background','executed':False,'reason':reason},**extra)

def cli_path():
    base=os.environ.get('APPDATA')
    if base:
        path=Path(base)/'npm/node_modules/@larksuite/cli/bin/lark-cli.exe'
        if path.is_absolute() and path.is_file() and path.resolve()==path:
            return path

def invoke(path,args):
    guard()
    p=subprocess.run([str(path),*args],stdin=subprocess.DEVNULL,capture_output=True,
                     creationflags=subprocess.CREATE_NO_WINDOW,timeout=18)
    if p.returncode:return {}
    return json.loads(p.stdout)

def feishu(job):
    op=job['op']
    params={}
    if op=='instance':
        require(set(job)<={'kind','app','op','code'} and re.fullmatch('[a-zA-Z0-9_-]{8,100}',job.get('code','')),'instance code')
        params['instance_code']=job['code']
        args=['approval','instances','get']
        scope='approval:instance:read'
    else:
        q=job.get('query')
        require(isinstance(q,str) and q.isprintable() and q.strip()==q and not q.startswith('-') and 2<=len(q)<=80,'keyword')
        require(set(job)<={'kind','app','op','query','since','until','cursor'},'unsupported filter')
        params=dict(page_size=10,keyword=q)
        if 'cursor' in job:
            token=job['cursor']
            require(isinstance(token,str) and token.isprintable() and not token.startswith('-') and 0<len(token)<=2048,'cursor')
            params['page_token']=token
        if 'since' in job or 'until' in job:
            lo,hi=[datetime.datetime.fromisoformat(job[k]) for k in ('since','until')]
            require(lo.tzinfo and hi.tzinfo and hi>lo and op!='initiated','time filter')
            params.update(start_timestamp=str(int(lo.timestamp())),end_timestamp=str(int(hi.timestamp())))
        if op=='messages':
            args=['im','+messages-search','--query',q,'--no-reactions','--page-size','10']
            if 'since' in job:args+=['--start',lo.isoformat(),'--end',hi.isoformat()]
            if 'cursor' in job:args+=['--page-token',token]
            scope='search:message'
        elif op=='initiated':
            args=['approval','instances','initiated']
            scope='approval:instance:read'
        else:
            args=['approval','tasks','query']
            params['topic']={'pending':'1','handled':'2'}[op]
            scope='approval:task:read'
    if op!='messages':args+=['--params',json.dumps(params)]
    path=cli_path()
    if not path:return stop('api_missing',next_route='authorized equivalent MCP only')
    try:
        auth=invoke(path,['auth','status','--json'])
        user=auth.get('identities',{}).get('user',{})
        if auth.get('brand')!='feishu' or user.get('available') is not True or user.get('tokenStatus')!='valid' or scope not in user.get('scope','').split():
            return stop('check_user_and_scope',scope=scope)
        response=invoke(path,args+['--as','user','--format','json'])
        data=response.get('data')
        if response.get('ok') is not True or response.get('identity')!='user' or not isinstance(data,dict):
            return stop('api_unverified_do_not_retry')
        if op=='instance':
            if data.get('instance_code')!=job['code']:return stop('instance_unverified')
        else:
            key={'messages':'messages','initiated':'instances'}.get(op,'tasks')
            if not isinstance(data.get(key),list):return stop('unexpected_response')
        return dict(route='feishu-api',scope=op,identity='user',data=data,executed=True)
    except (OSError,ValueError,AttributeError,subprocess.SubprocessError):
        return stop('api_unverified_do_not_retry')

def route(job,perform):
    from apps import run
    app=alias(job['app'])
    op=job.get('op')
    if app=='feishu' and op in READS:
        from fallback import follow
        require(type(job.get('foreground',False)) is bool,'foreground')
        return follow(job,feishu({k:v for k,v in job.items() if k!='foreground'}))
    if app in ('excel','word','powerpoint','sheets') and op=='sessions':
        require(set(job)<={'kind','op','app'},'surface only')
        return stop('host_call_required',route='host-mcp',tool=DOC,arguments=dict(surface=app))
    if op=='lookup' and app in ('聚水潭','jst','jushuitan'):
        require(set(job)<={'kind','op','app','sku','warehouse'} and isinstance(job.get('sku'),str)
                and 0<len(job['sku'].strip())<=128 and type(job.get('warehouse')) is int
                and job['warehouse']>=0,'exact sku and warehouse')
        return stop('host_call_required',route='host-mcp',tool='mcp__jst_pilot__lookup_sku',
                    arguments=dict(sku=job['sku'],warehouse=job['warehouse']))
    if app=='notion' and op=='search':
        require(set(job)=={'kind','op','app','query','workspace'} and all(isinstance(job[k],str) and
                0<len(job[k].strip())<=160 for k in ('workspace','query')),'scoped search')
        return stop('host_call_required',route='host-mcp',tool='mcp__codex_apps__notion_search',
                    arguments=dict(query=job['query'],query_type='internal',workspace=job['workspace']))
    if app=='wps' and op in ('scratch','workbook'):
        key='rows' if op=='scratch' else 'sheets'
        if key=='sheets':
            require(set(job)=={'kind','op','app',key,'armed'} and job['armed'] is True,'approval')
            return perform(dict(kind='workbook',sheets=job[key],armed=True))
        require(set(job)=={'kind','op','app',key},'isolated WPS only')
        return dict(perform(dict(kind='wps',rows=job[key])),route='wps-com')
    if op in INTERACTIVE:
        if job.get('foreground') is not True:return stop('foreground_disabled')
        job={k:v for k,v in job.items() if k!='foreground'}
    if 'query' in job and op is None:return stop('choose_search_scope')
    if app=='feishu' and op=='cards':
        try:return run(job)
        except ValueError:return stop('loaded_search_not_verified')
    result=run(job)
    if op=='adapt' and app=='feishu':
        result['api_candidates']=sorted(READS) if cli_path() else []
    return result
