# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""Opt-in loopback benchmark. Uses only synthetic rows, no arbitrary commands."""
from http.server import HTTPServer, BaseHTTPRequestHandler
import sys,time,secrets,sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'fast-computer-control/scripts'))
from office import Scratch
from native import guard
class Demo(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,data,html=False):
        raw=data.encode()
        self.send_response(200)
        self.send_header('Content-Type',('text/html' if html else 'text/plain')+'; charset=utf-8')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        if self.headers.get('Host')!=address:return self.send_error(403)
        if self.path=='/result':
            v=db.execute('select code,qty from orders order by qty desc limit 1').fetchone()
            return self.reply('%s / %s'%v if v else 'empty')
        if self.path not in ('/entry','/review'):return self.send_error(404)
        entry=self.path=='/entry'
        button='Preview' if entry else 'Read sample'
        action="fetch('/sample',{method:'POST',headers:{'X-Demo':'"+nonce+"'},body:document.querySelector('#qty').value})" if entry else "fetch('/result')"
        self.reply(f"""<!doctype html><title>FCC {button}</title><h1>FCC local sample</h1>
        <input id="qty" type="text" {'hidden' if not entry else ''}>
        <button type="button" id="go">{button}</button><output id="out">Ready</output>
        <script>document.querySelector('button').onclick=async()=>{{
        const r=await {action};document.querySelector('output').textContent=await r.text()
        }}</script>""",True)
    def do_POST(self):
        global book
        print('checks',self.headers.get('Origin')=='http://'+address,self.headers.get('X-Demo')==nonce,self.headers.get('Content-Length')=='1',flush=True)
        if (self.headers.get('Host')!=address or self.path!='/sample' or
            self.headers.get('Origin')!='http://'+address or self.headers.get('X-Demo')!=nonce or
            self.headers.get('Content-Length')!='1'):return self.send_error(403)
        q=self.rfile.read(1)
        if q not in [str(i).encode() for i in range(1,10)]:return self.send_error(400)
        qty=int(q[0:1])
        if db.execute('select count(*) from orders').fetchone()[0]+1!=qty:return self.send_error(409)
        guard()
        t=time.perf_counter()
        if book is None:book=Scratch()
        code='00123'
        assert_result=book.write([['ID','Qty'],[code,qty]])
        if not assert_result['verified']:raise RuntimeError('unverified')
        got=book.previous.Value2[1]
        db.execute('insert into orders values(?,?)',got)
        db.commit()
        print('WPS + SQLite ms',round((time.perf_counter()-t)*1e3,2),flush=True)
        self.reply('verified '+str(qty))
if __name__=='__main__':
    nonce=secrets.token_hex(24)
    address='127.0.0.1:49619'
    db=sqlite3.connect(':memory:')
    db.execute('create table orders(code text,qty integer primary key)')
    book=None
    with HTTPServer(('127.0.0.1',49619),Demo) as server:
        server.timeout=1
        end=time.monotonic()+300
        print('Loopback sample ready',flush=True)
        try:
            while time.monotonic()<end and not Path('demo.stop').exists():server.handle_request()
        finally:
            if book:book.close()
            db.close()
