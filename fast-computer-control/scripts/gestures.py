# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
from native import bind,guard,gui,msg,physical,read,require,api

def execute(job):
    title,cid=job['target'],job.get('control',101)
    w,e=bind(title,cid)
    op=job['op']
    bounds=gui.GetClientRect(e)
    if op=='locate':
        return dict(route='win32',foreground=gui.GetForegroundWindow()==w,size=bounds[2:])
    require(job.get('armed') is True and op in ('click','drag','shortcut','scroll','input'),'arm EDIT only')
    before=job['before']
    def check():
        guard()
        require(bind(title,cid)==(w,e) and gui.GetForegroundWindow()==w and
                gui.GetClientRect(e)==bounds and not any(api.GetAsyncKeyState(k)&32768 for k in (1,2,16,17,18,91,92)),'busy')
        require(read(e)==before,'changed')
    def point(p):
        x,y=p
        require(all(type(v)==int for v in p) and 0<=x<min(bounds[2],32768) and 0<=y<min(bounds[3],32768),'bounds')
        require(gui.WindowFromPoint(gui.ClientToScreen(e,(x,y)))==e,'occluded')
        return (y<<16)|x
    check()
    if op=='input':
        v=job['value']
        require(before=='' and isinstance(v,str) and v and v.isprintable() and len(v)<=256,'input')
        physical(w,e,v)
        require(bind(title,cid)==(w,e) and read(e)==v,'mismatch')
        return dict(route='SendInput',verified=True)
    if op in ('click','drag'):
        a=point(job['point'])
        b=point(job['end']) if op=='drag' else a
        check()
        try:
            msg(e,0x201,1,a)
            if op=='drag':
                check()
                msg(e,0x200,1,b)
        finally:
            if gui.IsWindow(e) and gui.GetParent(e)==w:msg(e,0x202,0,b)
    elif op=='shortcut':
        end=len(before.encode('utf-16le'))//2
        start,stop={'Ctrl+A':(0,end),'Home':(0,0),'End':(end,end)}[job['key']]
        msg(e,0xb1,start,stop)
    else:
        require(gui.GetWindowLong(e,-16)&4,'multiline only')
        msg(e,0x115,{'up':0,'down':1}[job['direction']])
    check()
    selection=msg(e,0xb0)
    pair=[selection&65535,selection>>16]
    if op=='shortcut':require(pair==[start,stop],'selection')
    return dict(route='win32',selection=pair,first_line=msg(e,0xce))
