# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Scoped accessibility adapters. No global keystrokes or clipboard."""
import time,re,os
from urllib.parse import urlsplit
import win32gui as g,win32process as wp
from native import require,guard
from office import image
from comtypes.client import GetModule,CreateObject
from comtypes import COMError
GetModule('UIAutomationCore.dll')
from comtypes.gen import UIAutomationClient as u
a=CreateObject(u.CUIAutomation,interface=u.IUIAutomation)
def pat(e,n):
    return e.GetCurrentPattern(getattr(u,'UIA_'+n+'PatternId')).QueryInterface(getattr(u,'IUIAutomation'+n+'Pattern'))
def find(e,typ=None,scope=4):
    cond=a.CreateTrueCondition() if typ is None else a.CreatePropertyCondition(u.UIA_ControlTypePropertyId,typ)
    xs=e.FindAll(scope,cond)
    return [xs.GetElement(i) for i in range(xs.Length)]
def one(items):
    require(len(items)==1,'missing or ambiguous target')
    return items[0]
def windows(names,classes):
    out=[]
    def collect(h,_):
        if g.IsWindowVisible(h) and not g.IsIconic(h) and g.GetClassName(h) in classes:
            try:
                if image(wp.GetWindowThreadProcessId(h)[1]) in names:out.append(h)
            except (OSError,ValueError): pass
        return True
    g.EnumWindows(collect,None)
    return out
def wait_for(fn,timeout=2):
    end=time.monotonic()+timeout
    while True:
        guard()
        try:r=fn()
        except COMError as ex:
            if ex.hresult not in (-2147220991,-2147417848,-2146233079):raise
            r=None
        if r:return r
        require(time.monotonic()<end,'state timeout')
        time.sleep(.06)
class Inventory:
    def __init__(self):
        targets=[]
        for h in windows(('chrome.exe','msedge.exe'),('Chrome_WidgetWin_1',)):
            r=a.ElementFromHandle(h)
            tabs=find(r,50019)
            for tab in tabs:
                if tab.CurrentName=='聚水潭 ERP':
                    targets.append((h,r,tab,tabs))
        self.h,self.r,self.tab,self.tabs=one(targets)
    def current(self):
        return pat(self.tab,'SelectionItem').CurrentIsSelected
    def page(self):
        docs=[]
        for e in find(self.r,50030):
            if e.CurrentName=='聚水潭 ERP':
                v=urlsplit(pat(e,'Value').CurrentValue)
                if v.scheme=='https' and v.hostname=='www.erp321.com' and v.path=='/epaas':docs.append(e)
        return one(docs)
    def read(self,sku=None,summary=False):
        old=one([e for e in self.tabs if pat(e,'SelectionItem').CurrentIsSelected])
        changed=not self.current()
        guard()
        if changed:pat(self.tab,'SelectionItem').Select()
        try:
            wait_for(self.current)
            time.sleep(.15)
            d=self.page()
            require(any(x.CurrentAutomationId=='sku_id' for x in find(d,50004)),'wrong page')
            def rows():return [x for x in find(d,50029) if 'art-table-row' in x.CurrentClassName.split()]
            row=rows()
            require(row,'no visible inventory')
            e=row[0]
            for _ in range(8):
                e=a.RawViewWalker.GetParentElement(e)
                if 'art-table-body' in e.CurrentClassName:break
            require('art-table-body' in e.CurrentClassName,'inventory grid')
            sc=pat(e,'Scroll')
            pos=sc.CurrentHorizontalScrollPercent
            def headers():
                return [x.CurrentName.strip() for x in find(d,50029) if 'art-table-header-cell' in x.CurrentClassName.split()]
            try:
                guard()
                require(self.current(),'switch')
                if pos>0:sc.SetScrollPercent(0,-1)
                keys=['商品编码','实际库存数','订单占有数','可用数']
                def ready():
                    names=headers()
                    return names if all(names.count(k)==1 for k in keys) else None
                names=wait_for(ready)
                time.sleep(.08)
                cols=[names.index(k) for k in keys]
                data=[]
                for row in rows():
                    cells=[c for c in find(row,scope=2) if "art-table-cell" in c.CurrentClassName.split()]
                    if len(cells)!=len(names): continue
                    vals=[cells[i].CurrentName.strip() for i in cols]
                    if not vals[0] or (sku and vals[0]!=sku):continue
                    if all(re.fullmatch(r'-?[\d,]+(?:\.\d+)?',v) for v in vals[1:]):data.append(vals)
                require(self.current() and data and headers()==names,'no exact row or page changed')
                if summary:return dict(rows=len(data),verified=True,scope='visible grid only')
                require(isinstance(sku,str) and sku and len(data)==1,'exact SKU required')
                return dict(zip(keys,data[0]),scope='visible grid only')
            finally:
                if pos>0 and self.current():
                    sc.SetScrollPercent(pos,-1)
                    wait_for(lambda:abs(sc.CurrentHorizontalScrollPercent-pos)<.6)
        finally:
            if changed and self.current():pat(old,'SelectionItem').Select()
def wechat_status():
    handles=windows(('weixin.exe','wechat.exe'),('Qt51514QWindowIcon','Qt51514QWindowOwnDCIcon','WeChatMainWndForPC'))
    for h in handles:
        root=a.ElementFromHandle(h)
        if any(x.CurrentName in ('进入微信','切换账号','登录','Log In') for x in find(root,50000)):
            return {'state':'login_required'}
        if root.CurrentClassName=='mmui::MainWindow' and any(x.CurrentName in ('搜索','Search') for x in find(root,50020)):
            return {'state':'ready'}
    return {'state':'unavailable'}
