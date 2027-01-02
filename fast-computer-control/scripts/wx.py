# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Weixin Windows 4.x. Local search only. No Enter, clipboard or chat actions."""
from desktop import a,find,windows,g,one,wait_for,pat
from native import guard,require
from remote import send,struct,api
from accelerate import choose
import time
def key(v,up=False):
    return struct.pack('<I4xHHII4xQ8x',1,0,api.MapVirtualKey(v,0),10 if up else 8,0,0)
def roots():
    for h in windows(('weixin.exe','wechat.exe'),('Qt51514QWindowIcon','Qt51514QWindowOwnDCIcon','Qt51514QWindowToolSaveBits')):
        yield h,a.ElementFromHandle(h)
def main():
    return one([(h,e) for h,e in roots() if e.CurrentClassName=='mmui::MainWindow'])
def label(r):
    return one([q for q in find(r,50020) if q.CurrentName in ('搜索','Search') and not q.CurrentIsOffscreen])
def search(text,method):
    h,r=main()
    guard()
    if g.GetForegroundWindow()!=h:r.SetFocus()
    wait_for(lambda:g.GetForegroundWindow()==h)
    def safe():
        guard()
        require(g.GetForegroundWindow()==h and not any(api.GetAsyncKeyState(k)&32768 for k in (1,2,16,17,18,91,92)),'user or focus change')
    safe()
    e=label(r)
    def focus():
        safe()
        q=a.GetFocusedElement()
        return q if q and q.CurrentClassName=='mmui::XValidatorTextEdit' and q.CurrentName in ('搜索','Search') and q.CurrentProcessId==r.CurrentProcessId else None
    if method=='shortcut':
        safe()
        send([key(17),key(70),key(70,True),key(17,True)])
    else:
        rc=e.CurrentBoundingRectangle
        pt=((rc.left+rc.right)//2,(rc.top+rc.bottom)//2)
        require(g.WindowFromPoint(pt)==h,'search obscured')
        old=api.GetCursorPos()
        try:
            guard()
            api.SetCursorPos(pt)
            wait_for(lambda:api.GetCursorPos()==pt,.2)
            safe()
            require(g.WindowFromPoint(pt)==h and api.GetCursorPos()==pt,'cursor')
            send([struct.pack('<I4xiiiII4xQ',0,0,0,0,f,0,0) for f in (2,4)])
        finally:
            guard()
            if api.GetCursorPos()==pt:api.SetCursorPos(old)
    f=wait_for(focus)
    v=pat(f,'Value')
    require(not v.CurrentIsReadOnly and v.CurrentValue=='' and a.CompareElements(f,focus()),'nonempty search')
    def matched():
        safe()
        for _,root in roots():
            if root.CurrentClassName=='mmui::SearchContentPopover' and root.CurrentProcessId==r.CurrentProcessId:
                if any(q.CurrentName==text and q.CurrentClassName=='mmui::XTableCell' for q in find(root,50007)):
                    return True
        return False
    try:
        guard()
        v.SetValue(text)
        wait_for(lambda:v.CurrentValue==text and matched(),3)
    finally:
        if g.GetForegroundWindow()==h and focus() and a.CompareElements(f,focus()) and v.CurrentValue==text:
            guard()
            v.SetValue('')
            safe()
            if focus() and a.CompareElements(f,focus()) and v.CurrentValue=='':
                # Address only the verified window. Global Esc belongs to the user.
                guard()
                g.PostMessage(h,0x100,27,0x10001)
                g.PostMessage(h,0x101,27,0xC0010001)
    time.sleep(.1)
    wait_for(lambda:not any(q.CurrentClassName=='mmui::SearchContentPopover' for _,q in roots()))
    label(r)
    return dict(exact_match=True,closed=True,sent=False)
def run_search(job):
    text=job.get('query','文件传输助手')
    require(isinstance(text,str) and 0<len(text)<=36 and text.isprintable() and text==text.strip(),'query')
    return choose('wechat',{'shortcut':lambda:search(text,'shortcut'),'targeted':lambda:search(text,'targeted')},job.get('compare',False))
