# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Isolated smoke and safety tests. No business accounts, no input to user documents."""
import os,sys,tempfile,json,unittest.mock as mock
from pathlib import Path
from measure import Client,base
import native
def check(ok,msg):
    if not ok: raise RuntimeError(msg)
def safety():
    with mock.patch.object(native.api,'GetAsyncKeyState',return_value=0x8000):
        try:native.guard()
        except ValueError: pass
        else:raise RuntimeError('Esc')
    with mock.patch.object(native.gui,'GetForegroundWindow',return_value=0):
        for f in (native.directed,native.physical):
            try:f(1,1,'x')
            except ValueError:pass
            else:raise RuntimeError('foreground')
    print('Esc and foreground checks passed (mocked)')
def run(full=False):
    safety()
    with tempfile.TemporaryDirectory() as root:
        os.environ['FCC_EXPORT_DIR']=root
        c=Client(base/'server.py')
        try:
            def go(*jobs,fail=False):
                x=c.call('auto',dict(jobs=jobs),fail)
                return None if fail else json.loads(x)
            status=dict(kind='status')
            start=go(status)[0]
            check(start['version']=='0.6.8','version')
            check(go(dict(kind='capabilities'))[0]['trace']['outcome']=='ok','trace')
            go(dict(kind='windows',op='click',target='Unknown'),fail=True)
            go(dict(kind='web',url='http://localhost/admin'),fail=True)
            check(len(c.tools)==4,'tools')
            check(go(dict(kind='catalog',app='企微'))[0]['app']=='wecom','app catalog')
            check(go(dict(kind='chrome',app='小红书'))[0]['bind']=='siteScope','site mapping')
            go(dict(kind='chrome',app='notepad'),fail=True)
            go(dict(kind='capture',sources=[],armed=False),fail=True)
            row=['001','2026-12-01','JPY',50]
            check(go(dict(kind='reconcile',left=[row],right=[row]))[0]['counts']['equal']==1,'comparison')
            sample=go(dict(kind='ledger',base='EUR',currency='USD',rate='0.90',
                           left=[['a',100,None],['b',300,None]],right=[['c',360,400]]))[0]
            check(sample['difference']==0 and sample['groups'][0]['indices']==[0,1],'ledger')
            go(dict(kind='workbook',armed=False,sheets=[]),fail=True)
            host=go(dict(kind='chrome'))[0]
            check(host['version']==start['version'] and host['module']==(base/'chrome.mjs').as_uri() and not host['executed'] and host['learning']=='local verified route medians' and
                  host['trace']['outcome']=='not_executed','chrome host boundary')
            go(dict(kind='chrome',op='publish'),fail=True)
            go(dict(kind='chrome'),status,fail=True)
            go(dict(kind='desktop',target='Unknown',actions=[dict(value='x',before='')]),fail=True)
            go(dict(kind='desktop',target='Unknown',actions=[dict(value='x',before='',events=True,source='x')]),fail=True)
            go(dict(kind='desktop',target='FCC Target',actions=[dict(value='x',before='')]),fail=True)
            go(dict(kind='send'),fail=True)
            go(dict(kind='site',path='/admin'),fail=True)
            go(dict(kind='remote_check',machine='unknown'),fail=True)
            go(dict(kind='remote_scroll',machine='unknown'),fail=True)
            go(dict(kind='wechat',query='bad\ntext'),fail=True)
            go(dict(kind='inventory'),fail=True)
            go(*([status]*65),fail=True)
            print('scope and batch checks passed')
            if full:
                check(go(dict(kind='wps',rows=[['00123',12],['12',6]]))[0]['verified'],'identifier types')
                second=go(dict(kind='wps',rows=[['00042',13],['09',0]]))[0]
                check(second['verified'] and second['trace']['phase']=='replan' and second['trace']['preferred']=='com-range','same size overwrite')
                go(dict(kind='wps',rows=[['=2+2',2],['03',0]]),fail=True)
                check(go(dict(kind='wps',rows=[[7]]))[0]['verified'],'resize')
                x=go(dict(kind='wps',rows=[['Sample',123],['Verified',456]],export=True))[0]
                from zipfile import ZipFile
                with ZipFile(Path(root)/x['file']) as z:
                    xml=z.read('xl/worksheets/sheet1.xml')
                    check(b'>123<' in xml and b'>456<' in xml and b'Verified' in z.read('xl/sharedStrings.xml'),'xlsx')
                print('WPS export xml verified')
            end=go(status)[0]
            check(start['pid']==end['pid'],'session changed')
            print('MCP session verified',end)
        finally:c.close()
if __name__=='__main__':run('--full' in sys.argv)
