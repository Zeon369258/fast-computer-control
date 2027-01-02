# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Recognize the focused Feishu search editor, never a message composer."""
import ctypes as ct,struct
from native import require,guard,gui,api

def focused_search(hwnd,pid):
    from desktop import a,pat
    if gui.GetForegroundWindow()!=hwnd:return None
    e=a.GetFocusedElement()
    if not e or not e.CurrentHasKeyboardFocus or e.CurrentIsPassword or e.CurrentIsOffscreen:return None
    if 'editor-kit-container' not in e.CurrentClassName.split():return None
    p=e
    classes=set()
    for _ in range(24):
        if not p or p.CurrentProcessId!=pid:return None
        classes.update(p.CurrentClassName.split())
        if p.CurrentNativeWindowHandle==hwnd:break
        p=a.RawViewWalker.GetParentElement(p)
    else:return None
    if not {'serp-search-bar','serp-container'}<=classes:return None
    return pat(e,'Text').DocumentRange.GetText(256).strip('\r\n\u200b')

def fill(hwnd,pid,text,check):
    from desktop import wait_for
    require(type(text) is str and 1<=len(text)<=64 and text.isprintable() and text.strip()==text,'query')
    require(ct.sizeof(ct.c_void_p)==8,'x64')
    keys=b''.join(struct.pack('<I4xHHII4xQ8x',1,0,ch,f,0,0)
        for ch in memoryview(text.encode('utf-16le')).cast('H') for f in (4,6))
    check()
    require(focused_search(hwnd,pid)=='','editor changed')
    guard()
    require(gui.GetForegroundWindow()==hwnd and not any(api.GetAsyncKeyState(i)&32768
            for i in (1,2,16,17,18,91,92)),'busy')
    require(ct.windll.user32.SendInput(len(keys)//40,keys,40)==len(keys)//40,'input incomplete')
    wait_for(lambda:focused_search(hwnd,pid)==text)
    check()
