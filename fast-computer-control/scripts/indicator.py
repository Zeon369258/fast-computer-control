# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Non-activating per-monitor feedback and a latched Escape for one takeover."""
from contextlib import contextmanager
import ctypes as ct
import os, threading, time
import win32api as api, win32gui as g, win32con as c

_active=None
class Cancelled(RuntimeError):pass

def checkpoint():
    if _active is not None and _active.cancel.is_set():
        raise Cancelled('FCC stopped: Esc or indicator lost. Do not resume automatically.')

class Ring:
    def __init__(self):
        self.ready=threading.Event()
        self.done=threading.Event()
        self.cancel=threading.Event()
        self.windows=[]
        self.failure=None
        self.worker=threading.Thread(target=self.display,daemon=True)

        self.pauses=0

    def yield_to_user(self,hwnd):
        checkpoint()
        paused=False
        while (api.GetTickCount()-api.GetLastInputInfo())%2**32<600:
            if not paused:self.pauses+=1
            paused=True
            self.cancel.wait(.04)
            checkpoint()
        if hwnd and g.GetForegroundWindow()!=hwnd:
            raise Cancelled('FCC focus changed. Check the target before resuming.')

    def paint(self,h,msg,w,l):
        if msg==c.WM_HOTKEY:
            self.cancel.set()
            return 0
        if msg==c.WM_NCHITTEST:return c.HTTRANSPARENT
        if msg==c.WM_PAINT:
            dc,ps=g.BeginPaint(h)
            try:
                _,_,width,height=g.GetClientRect(h)
                g.FillRect(dc,(0,0,width,height),self.brush)
                g.SetBkMode(dc,c.TRANSPARENT)
                g.SetTextColor(dc,api.RGB(39,20,2))
                previous=g.SelectObject(dc,self.font)
                g.DrawText(dc,'FCC 正在控制电脑   ·   Esc 退出',-1,(0,0,width,36),
                           c.DT_CENTER|c.DT_VCENTER|c.DT_SINGLELINE)
                g.SelectObject(dc,previous)
            finally:g.EndPaint(h,ps)
            return 0
        if msg in (c.WM_CLOSE,c.WM_DISPLAYCHANGE,c.WM_DESTROY):
            if not self.done.is_set():self.cancel.set()
            return 0
        return g.DefWindowProc(h,msg,w,l)

    def display(self):
        instance=api.GetModuleHandle(None)
        name='FCC_Orange_'+str(os.getpid())
        registered=hotkey=False
        try:
            ct.windll.user32.SetThreadDpiAwarenessContext(ct.c_void_p(-4))
            wc=g.WNDCLASS()
            wc.hInstance=instance
            wc.lpszClassName=name
            wc.lpfnWndProc=self.paint
            g.RegisterClass(wc)
            registered=True
            self.brush=g.CreateSolidBrush(api.RGB(255,136,24))
            lf=g.LOGFONT()
            lf.lfFaceName='Microsoft YaHei UI'
            lf.lfHeight=-17
            lf.lfWeight=700
            self.font=g.CreateFontIndirect(lf)
            flags=c.WS_EX_TOPMOST|c.WS_EX_NOACTIVATE|c.WS_EX_TOOLWINDOW|c.WS_EX_LAYERED|c.WS_EX_TRANSPARENT
            for _,_,(x,y,r,b) in api.EnumDisplayMonitors():
                w,h=r-x,b-y
                win=g.CreateWindowEx(flags,name,'FCC',c.WS_POPUP,x,y,w,h,0,0,instance,None)
                self.windows.append(win)
                region=ct.windll.gdi32.CreateRectRgn(0,0,w,h)
                for rect,mode in [((5,5,w-5,h-5),c.RGN_DIFF),((w//2-150,0,w//2+150,36),c.RGN_OR)]:
                    part=ct.windll.gdi32.CreateRectRgn(*rect)
                    g.CombineRgn(region,region,part,mode)
                    g.DeleteObject(part)
                if not ct.windll.user32.SetWindowRgn(ct.c_void_p(win),region,False):
                    g.DeleteObject(region)
                    raise RuntimeError('region failed')
                g.SetLayeredWindowAttributes(win,0,247,c.LWA_ALPHA)
            if not self.windows:raise RuntimeError('no display')
            if not ct.windll.user32.RegisterHotKey(ct.c_void_p(self.windows[0]),1,0x4000,c.VK_ESCAPE):
                raise RuntimeError('Escape unavailable')
            hotkey=True
            for win in self.windows:
                g.ShowWindow(win,c.SW_SHOWNOACTIVATE)
                g.UpdateWindow(win)
                if not g.IsWindowVisible(win):raise RuntimeError('not visible')
            self.ready.set()
            until=time.monotonic()+90
            while not self.done.wait(.008):
                if (g.PumpWaitingMessages() or self.cancel.is_set() or api.GetAsyncKeyState(27)&32768
                        or time.monotonic()>until or not all(g.IsWindowVisible(h) for h in self.windows)):
                    self.cancel.set()
                    break
        except Exception as ex:
            self.failure=type(ex).__name__+': '+str(ex)
            self.cancel.set()
        finally:
            self.ready.set()
            if hotkey:ct.windll.user32.UnregisterHotKey(ct.c_void_p(self.windows[0]),1)
            for win in self.windows:
                if g.IsWindow(win):g.DestroyWindow(win)
            if registered:g.UnregisterClass(name,instance)
            for obj in ('font','brush'):
                if hasattr(self,obj):g.DeleteObject(getattr(self,obj))

@contextmanager
def takeover():
    global _active
    if _active is not None:raise RuntimeError('already active')
    ring=Ring()
    _active=ring
    try:
        ring.worker.start()
        if not ring.ready.wait(3) or ring.failure:raise RuntimeError('indicator or Escape unavailable')
        ring.cancel.wait(.65)
        checkpoint()
        try:yield ring
        finally:checkpoint()
    finally:
        ring.done.set()
        if ring.worker.ident is not None:ring.worker.join(3)
        _active=None
        if ring.worker.is_alive():raise Cancelled('FCC indicator failed to close. Stop.')
