# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
import win32gui as g, win32con as c, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path!='/': return self.send_error(404)
        body=('<title>FCC lab</title>'+''.join(f'<label>Field {i}<input id="f{i}"></label><br>' for i in range(1,7))+"""<button onclick="check()">Check</button><output id="result"></output>
<script>function check(){let a=[...document.querySelectorAll('input')]; result.textContent=a.every((x,i)=>x.value==='Demo'+(i+1))?'PASS':'FAIL';a.forEach(x=>x.value='')}</script>""").encode()
        self.send_response(200)
        self.send_header('Content-Type','text/html')
        self.end_headers()
        self.wfile.write(body)
    def log_message(self,*args): pass
http=ThreadingHTTPServer(('127.0.0.1',49731),Page)
threading.Thread(target=http.serve_forever,daemon=True).start()
windows=[]
for i,title in enumerate(['FCC Source','FCC Target']):
    w=g.CreateWindow('STATIC',title,c.WS_OVERLAPPEDWINDOW|c.WS_VISIBLE,120+420*i,180,400,180,0,0,0,None)
    windows.append(w)
    g.ShowWindow(w,5)
    g.CreateWindow('EDIT','Demo123' if i==0 else '',c.WS_VISIBLE|c.WS_CHILD|c.WS_BORDER|c.ES_AUTOHSCROLL,30,36,300,45,w,101,0,None)
    g.CreateWindow('STATIC','Local speed test',c.WS_VISIBLE|c.WS_CHILD,30,90,200,25,w,102,0,None)
print(os.getpid(),flush=True)
def watch():
    end=time.monotonic()+1800
    while time.monotonic()<end and not Path(sys.argv[1]).exists() and all(map(g.IsWindow,windows)):
        time.sleep(.2)
    g.PostMessage(windows[-1],c.WM_CLOSE,0,0) if g.IsWindow(windows[-1]) else None
    os._exit(0)
threading.Thread(target=watch,daemon=True).start()
g.PumpMessages()
