# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""One pre-authorized Chrome XLSX or CSV download. Caller owns the device lock."""
import csv,time,zipfile,re,os
from pathlib import Path

def valid(path):
    try:
        with zipfile.ZipFile(path) as z:
            return {'[Content_Types].xml','xl/workbook.xml'}<=set(z.namelist()) and z.testzip() is None
    except (OSError,zipfile.BadZipFile,EOFError):
        return False

def valid_csv(path, encoding, expected_rows):
    # Data only. Never launch CSV or evaluate spreadsheet expressions.
    try:
        with open(path, encoding=encoding, newline="") as stream:
            count = width = 0
            for row in csv.reader(stream, strict=True):
                if not row:
                    continue
                if any("\x00" in field for field in row):
                    return False
                if not width:
                    width = len(row)
                    if width < 2 or not any(field.strip() for field in row):
                        return False
                if len(row) != width:
                    return False
                count += 1
            return count == expected_rows + 1
    except (OSError, UnicodeError, csv.Error):
        return False

def receive(owner,folder,prefix,approved=False,timeout=45,*,extension="xlsx",encoding="utf-8-sig",expected_rows=None):
    from desktop import guard,require,g,wp,image,windows,a,find,one,pat
    root=Path(folder)
    require(approved is True and isinstance(owner,int) and owner>0 and 0<timeout<=120,'approval')
    require(root.is_absolute() and root.is_dir() and root.resolve()==root and
            re.fullmatch('[a-zA-Z]:',root.drive) and re.fullmatch(r'[\w -]{2,80}',prefix),'scope')
    require(extension in ("xlsx","csv") and encoding in ("utf-8-sig","gb18030")
            and ((extension == "xlsx" and expected_rows is None) or
                 (extension == "csv" and type(expected_rows) is int and expected_rows >= 1)), "format")
    def check():
        guard()
        require(g.IsWindow(owner) and g.GetClassName(owner)=='Chrome_WidgetWin_1'
            and image(wp.GetWindowThreadProcessId(owner)[1])=='chrome.exe','window changed')
    check()
    pid=wp.GetWindowThreadProcessId(owner)[1]
    start=time.monotonic()
    target=None
    previous=None
    while time.monotonic()-start<timeout:
        check()
        require(wp.GetWindowThreadProcessId(owner)[1]==pid,'window changed')
        dialogs=[h for h in windows({'chrome.exe'},{'#32770'}) if g.GetAncestor(h,3)==owner]
        if target is None and dialogs:
            h=one(dialogs)
            require(g.GetWindowText(h) in ('另存为','Save As'),'unexpected dialog')
            e=a.ElementFromHandle(h)
            edit=pat(one([x for x in find(e,50004) if x.CurrentAutomationId=='1001']),'Value')
            name=edit.CurrentValue
            require(re.fullmatch(re.escape(prefix)+r'[\w ()-]*\.'+extension,name,re.I) and not (root/name).is_reserved(),'filename')
            target=root/name
            require(not os.path.lexists(target),'exists')
            button=one([x for x in find(e,50000) if x.CurrentAutomationId=='1' and x.CurrentName in ('保存(S)','Save','保存','&Save')])
            seen=time.monotonic()
            edit.SetValue(str(target))
            check()
            require(edit.CurrentValue==str(target) and not os.path.lexists(target)
                and g.GetAncestor(h,3)==owner and g.GetWindowText(h) in ('另存为','Save As'),'stop')
            pat(button,'Invoke').Invoke()
            sent=time.monotonic()
        elif target is not None:
            require(not dialogs or dialogs==[h],'unexpected confirmation')
            if not dialogs and target.is_file() and not os.path.lexists(str(target)+'.crdownload') and target.resolve()==target:
                stat=target.stat()
                marker=(stat.st_size,stat.st_mtime_ns)
                if marker != previous:
                    previous=marker
                    time.sleep(.15)
                    continue
                require(valid(target) if extension == "xlsx" else valid_csv(target,encoding,expected_rows),
                        "invalid report: check file, encoding and expected row count")
                require(target.resolve()==target and (target.stat().st_size,target.stat().st_mtime_ns)==marker, "file changed")
                return dict(path=str(target),detectMs=(seen-start)*1000,saveMs=(sent-seen)*1000,
                            totalMs=(time.monotonic()-start)*1000)
        time.sleep(.1)
    raise TimeoutError('inspect destination and dialog before continuing' if target else 'no matching dialog')

if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('owner',type=int)
    cli.add_argument('folder')
    cli.add_argument('prefix')
    cli.add_argument('--extension',choices=['xlsx','csv'],default='xlsx')
    cli.add_argument('--encoding',choices=['utf-8-sig','gb18030'],default='utf-8-sig')
    cli.add_argument('--expected-rows',type=int)
    cli.add_argument('--approved',action='store_true')
    from control import desktop_control
    with desktop_control():print(receive(**vars(cli.parse_args())))
