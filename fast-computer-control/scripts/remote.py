# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Closed-loop ToDesk validation on a cooperating WPS test window."""
import time,ctypes as ct,struct,re
import win32api as api,win32gui as g
from native import require,guard
from desktop import windows,one,a,wait_for
from PIL import ImageGrab
def active(machine):
    require(re.fullmatch(r'[A-Za-z0-9-]{4,40}',machine),'device name')
    return one([h for h in windows(('todesk.exe',),('H-SMILE-FRAME',)) if g.GetWindowText(h) in (machine,machine+'办公室')])
def sample(h):
    guard()
    require(g.GetForegroundWindow()==h,'ToDesk not active')
    l,t,r,b=g.GetWindowRect(h)
    rect=(l+(r-l)//4,t+(b-t)//4,r-(r-l)//4,b-(b-t)//4)
    return rect,ImageGrab.grab(rect)
def similar(x,y,delta=26):return max(abs(a-b) for a,b in zip(x,y))<=delta
def locate(h):
    (l,t,_,_),im=sample(h)
    pts=[(i,j) for j in range(0,im.height,6) for i in range(0,im.width,6) if similar(im.getpixel((i,j)),(246,54,178))]
    require(len(pts)>65,'no marker')
    xs,ys=zip(*pts)
    width=max(xs)-min(xs)+6;height=max(ys)-min(ys)+6
    require(3.0<width/height<4.1 and len(pts)*36>width*height*.65,'bad marker')
    x=min(xs)+width//8;y=(max(ys)+min(ys))//2
    require(all(similar(im.getpixel((i,j)),(21,35,56)) for i,j in [(min(xs)-16,y),(max(xs)+16,y),(x,min(ys)-15),(x,max(ys)+15)] if 0<i<im.width and 0<j<im.height),'wrong panel')
    return (l+x,t+y)
def check(h,pt,rgb):
    guard()
    x,y=pt
    require(g.GetForegroundWindow()==h and g.GetAncestor(g.WindowFromPoint(pt),2)==h,'remote focus')
    im=ImageGrab.grab((x-4,y-4,x+4,y+4))
    return similar(im.resize((1,1)).getpixel((0,0)),rgb)
def send(records):
    guard()
    require(ct.sizeof(ct.c_void_p)==8 and ct.windll.user32.SendInput(len(records),b''.join(records),40)==len(records),'input failed')
def verify_remote(machine):
    h=active(machine)
    require(g.GetForegroundWindow()==h,'focus ToDesk before test')
    pt=locate(h)
    old=api.GetCursorPos()
    require(not any(api.GetAsyncKeyState(k)&32768 for k in (1,2,16,17,18,91,92)),'busy')
    try:
        guard()
        api.SetCursorPos(pt)
        wait_for(lambda:api.GetCursorPos()==pt,.2)
        require(check(h,pt,(246,54,178)) and api.GetCursorPos()==pt,'wrong surface')
        send([struct.pack('<I4xiiiII4xQ',0,0,0,0,f,0,0) for f in (2,4)])
        wait_for(lambda:check(h,pt,(253,167,40)),4)
        require(api.GetCursorPos()==pt and check(h,pt,(253,167,40)),'handoff')
        send([struct.pack('<I4xHHII4xQ8x',1,0,api.MapVirtualKey(ord(c),0),f,0,0) for c in '314' for f in (8,10)])
        wait_for(lambda:check(h,pt,(25,232,131)),12)
        return {'route':'ToDesk visual','verified_cells':20}
    finally:
        guard()
        if api.GetCursorPos()==pt:api.SetCursorPos(old)


def guarded_scroll(job,state):
    """Single scroll with one-use, short-lived target binding. Never outputs pixels."""
    import secrets
    from PIL import ImageChops,ImageStat
    name=job['machine']
    h=active(name)
    rect,im=sample(h)
    def thumb(pic):return pic.convert('L').resize((96,64))
    def distance(p,q):return ImageStat.Stat(ImageChops.difference(p,q)).mean[0]
    if job['kind']=='remote_view':
        token=secrets.token_hex(10)
        state['view']=(name,h,rect,thumb(im),time.monotonic(),token)
        return dict(token=token,expires_seconds=15,active=True)
    saved=state.pop('view',None)
    require(saved and saved[0:3]==(name,h,rect) and job.get('token')==saved[5] and time.monotonic()-saved[4]<15,'stale view')
    require(job.get('armed') is True and job.get('direction') in ('up','down'),'confirm scroll')
    require(distance(saved[3],thumb(im))<1.5,'screen changed')
    pos=api.GetCursorPos()
    require(rect[0]<pos[0]<rect[2] and rect[1]<pos[1]<rect[3] and g.GetAncestor(g.WindowFromPoint(pos),2)==h,'point at content')
    require(not any(api.GetAsyncKeyState(k)&32768 for k in (1,2,16,17,18,91,92)) and g.GetForegroundWindow()==h and api.GetCursorPos()==pos,'busy')
    send([struct.pack('<I4xiiiII4xQ',0,0,0,120 if job['direction']=='up' else -120,0x0800,0,0)])
    time.sleep(.35)
    newrect,new=sample(h)
    return dict(sent_one_tick=True,screen_changed=newrect==rect and distance(thumb(im),thumb(new))>1.5,verify_content=True)
