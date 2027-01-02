# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Session scoped MCP stdio. Local sandbox allowlist is set by its launcher."""
import os, time, ctypes as ct, struct

import win32gui as gui, win32api as api, win32process as proc
pid=int(os.environ.get("FCC_PID","0"))
titles=os.environ.get("FCC_TITLES","FCC Source|FCC Target").split("|")
url=os.environ.get("FCC_URL","")


def require(ok,reason):
    if not ok: raise ValueError(reason)

def guard():
    from indicator import checkpoint
    checkpoint()
    require(not api.GetAsyncKeyState(27)&0x8000,"Esc held, stopped")

bindings={}
def bind(title,cid):
    guard()
    require(pid>0 and title in titles,"unapproved window")
    key=(title,cid)
    matches=[]
    def collect(h,_):
        if proc.GetWindowThreadProcessId(h)[1]==pid and gui.GetWindowText(h)==title and gui.IsWindowVisible(h):
            matches.append(h)
        return True
    if key in bindings:
        h=bindings[key]
        require(gui.IsWindow(h),"window closed")
        collect(h,None)
    else: gui.EnumWindows(collect,None)
    require(len(matches)==1,"window not unique")
    w=matches[0]
    e=gui.GetDlgItem(w,cid)
    require(proc.GetWindowThreadProcessId(e)[1]==pid and gui.GetClassName(e).lower()=="edit" and gui.IsWindowVisible(e) and gui.IsWindowEnabled(e)
            and not gui.GetWindowLong(e,-16)&0x820,"requires plain writable EDIT")
    require(key not in bindings or bindings[key]==w,"target changed")
    bindings[key]=w
    return w,e

def msg(e,m,n=0,p=0):
    out=ct.c_size_t()
    require(ct.windll.user32.SendMessageTimeoutW(ct.c_void_p(e),m,n,p,2,500,ct.byref(out)),"control timeout")
    return out.value
def read(e):
    buf=ct.create_unicode_buffer(1025)
    require(msg(e,13,1025,buf)<1024,"too long")
    return buf.value

def physical(w,e,value):
    require(gui.GetForegroundWindow()==w,"bring approved window to foreground")
    l,t,r,b=gui.GetWindowRect(e)
    pt=((l+r)//2,(t+b)//2)
    require(gui.WindowFromPoint(pt)==e,"occluded")
    old=api.GetCursorPos()
    try:
        guard()
        require(not any(api.GetAsyncKeyState(i)&32768 for i in [1,2,16,17,18,91,92]),"busy")
        api.SetCursorPos(pt)
        until=time.monotonic()+.08
        while api.GetCursorPos()!=pt and time.monotonic()<until:
            guard()
            require(gui.GetForegroundWindow()==w,"focus changed")
            ct.windll.kernel32.SwitchToThread()
        require(api.GetCursorPos()==pt,"cursor position")
        require(gui.GetForegroundWindow()==w and gui.WindowFromPoint(api.GetCursorPos())==e,"focus changed")
        guard()
        def send(records):
            guard()
            buf=b"".join(records)
            require(ct.windll.user32.SendInput(len(records),buf,40)==len(records),"input failed")
        require(ct.sizeof(ct.c_void_p)==8,"64-bit Windows only")
        send([struct.pack("<I4xiiiII4xQ",0,0,0,0,f,0,0) for f in [2,4]])
        end=time.monotonic()+.5
        def focused():
            info=(ct.c_uint32*18)()
            info[0]=72
            return (gui.GetForegroundWindow()==w and ct.windll.user32.GetGUIThreadInfo(0,info)
                    and ct.c_void_p.from_buffer(info,16).value==e)
        while not focused():
            guard()
            require(time.monotonic()<end,"focus timeout")
            ct.windll.kernel32.SwitchToThread()
        guard()
        require(focused() and read(e)=="" and gui.WindowFromPoint(pt)==e and focused(),"target changed")
        guard()
        send([struct.pack("<I4xHHII4xQ8x",1,0,ch,f,0,0) for ch in memoryview(value.encode("utf-16le")).cast("H") for f in [4,6]])
        while read(e)!=value:
            guard()
            require(time.monotonic()<end,"input mismatch")
            ct.windll.kernel32.SwitchToThread()
    finally:
        guard()
        if old!=pt and api.GetCursorPos()==pt: api.SetCursorPos(old)

def directed(w,e,value):
    require(gui.GetForegroundWindow()==w,"foreground")
    l,t,r,b=gui.GetWindowRect(e)
    pt=((l+r)//2,(t+b)//2)
    require(gui.WindowFromPoint(pt)==e,"occluded")
    x,y=gui.ScreenToClient(e,pt)
    xy=(y<<16)|x
    guard()
    msg(e,0x201,1,xy)
    msg(e,0x202,0,xy)
    info=(ct.c_uint32*18)()
    info[0]=72
    require(gui.GetForegroundWindow()==w and ct.windll.user32.GetGUIThreadInfo(0,info)
            and ct.c_void_p.from_buffer(info,16).value==e and msg(e,14)==0,"focus mismatch")
    guard()
    require(msg(e,12,0,ct.c_wchar_p(value)),"write failed")

def edit_batch(target:str,actions:list[dict],control:int=101)->str:
    """Each step {op: input|write|copy, before: exact prior text, value: expected final text, source?: window title}. Input requires foreground and empty EDIT. Copy uses same control ID."""
    require(0<len(actions)<=16,"size")
    for i,a in enumerate(actions):
        w,e=bind(target,control)
        v=a["value"]
        require(isinstance(v,str) and len(v)<=256 and v.isprintable() and read(e)==a["before"],f"step {i}: prior mismatch")
        if a["op"] in ("input","directed"):
            require(v and not a["before"],"empty field required")
            (physical if a["op"]=="input" else directed)(w,e,v)
        else:
            if a["op"]=="copy":
                v2=read(bind(a["source"],control)[1])
                require(v2==v,"source mismatch")
                v=v2
            else: require(a["op"]=="write","invalid operation")
            guard()
            require(bind(target,control)==(w,e) and read(e)==a["before"],"target changed")
            require(msg(e,12,0,ct.c_wchar_p(v)),"write refused")
        require(read(e)==v,f"step {i}: mismatch")
    return "verified"
