# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
"""WPS ET. Only create and edit an isolated unsaved scratch book."""
import os,math
import win32process as wp,win32api as api,ctypes as ct
from native import guard,require

def image(pid):
    k=ct.windll.kernel32
    k.OpenProcess.restype=ct.c_void_p
    handle=ct.c_void_p(k.OpenProcess(0x1000,False,pid))
    require(handle.value,'process')
    try:
        name=ct.create_unicode_buffer(2048)
        n=ct.c_uint(len(name))
        require(k.QueryFullProcessImageNameW(handle,0,name,ct.byref(n)),'process identity')
        return os.path.basename(name.value).lower()
    finally:k.CloseHandle(handle)

class Scratch:
    def __init__(self):
        import win32com.client
        old=set(wp.EnumProcesses())
        app=win32com.client.DispatchEx('ket.Application')
        self.pid=wp.GetWindowThreadProcessId(app.Hwnd)[1]
        self.exe=image(self.pid)
        require(self.pid not in old and self.exe in ('et.exe','wps.exe') and not app.Visible and app.Workbooks.Count==0,'ET isolation')
        self.app=app
        self.book=app.Workbooks.Add()
        self.tab=self.book.Worksheets(1)
        self.name=self.book.Name
        self.version=str(app.Version)
        self.previous=None
        self.shape=None
    def owned(self):
        return (not self.app.Visible and self.app.Workbooks.Count==1 and self.book.Name==self.name and
                wp.GetWindowThreadProcessId(self.app.Hwnd)[1]==self.pid and not self.book.Path)
    def write(self,rows):
        require(self.owned(),'ownership')
        require(isinstance(rows,list) and 1<=len(rows)<=1000 and isinstance(rows[0],list) and 1<=len(rows[0])<=32,'size')
        n=len(rows[0])
        for r in rows:
            require(isinstance(r,list) and len(r)==n,'shape')
            for v in r:
                require((type(v) in (int,float) and abs(v)<1e12 and math.isfinite(v)) or
                        (isinstance(v,str) and 0<len(v)<=256 and v.isprintable() and v.strip() and v.lstrip()[0] not in '=+-@'),'unsafe cell')
        guard()
        size=(len(rows),n)
        if self.shape==size and self.previous is not None:
            region=self.previous
        else:
            region=self.tab.Range(self.tab.Cells(1,1),self.tab.Cells(len(rows),n))
            if self.previous is not None:self.previous.ClearContents()
        self.shape=None
        expected=tuple(tuple(r) for r in rows)
        region.NumberFormat='@'
        region.Value2=expected if len(rows)*n>1 else rows[0][0]
        # Preserve text identifiers during assignment without changing numeric values.
        region.NumberFormat='General'
        self.previous=region
        actual=region.Value2
        if len(rows)*n==1:actual=((actual,),)
        require(tuple(map(tuple,actual))==expected,'cell mismatch')
        self.shape=size
        return dict(adapter='wps-et',pid=self.pid,exe=self.exe,version=self.version,cells=n*len(rows),verified=True)
    def export(self):
        from pathlib import Path
        from uuid import uuid4
        from zipfile import ZipFile
        root=Path(os.environ.get('FCC_EXPORT_DIR',''))
        require(root.is_absolute() and root.is_dir() and self.owned() and self.previous is not None,'export disabled')
        guard()
        dest=root/('FCC_'+uuid4().hex+'.xlsx')
        require(not dest.exists(),'collision')
        self.book.SaveCopyAs(str(dest))
        with ZipFile(dest) as z:
            require('xl/workbook.xml' in z.namelist() and z.testzip() is None,'export integrity')
        return dest.name
    def close(self):
        if self.owned():
            self.book.Close(False)
            if not self.app.Visible and not self.app.Workbooks.Count:self.app.Quit()
