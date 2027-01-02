# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""One pre-authorized Chrome XLSX download. Caller owns the device lock."""
import time,zipfile,re,os
from pathlib import Path

def valid(path):
    try:
        with zipfile.ZipFile(path) as z:
            return {'[Content_Types].xml','xl/workbook.xml'}<=set(z.namelist()) and z.testzip() is None
    except (OSError,zipfile.BadZipFile,EOFError):
        return False

def receive(owner,folder,prefix,approved=False,timeout=45):
    from desktop import guard,require,g,wp,image,windows,a,find,one,pat
    root=Path(folder)
    require(approved is True and isinstance(owner,int) and owner>0 and 0<timeout<=120,'approval')
    require(root.is_absolute() and root.is_dir() and root.resolve()==root and
            re.fullmatch('[a-zA-Z]:',root.drive) and re.fullmatch(r'[\w -]{2,80}',prefix),'scope')
    def check():
        guard()
        require(g.IsWindow(owner) and g.GetClassName(owner)=='Chrome_WidgetWin_1'
            and image(wp.GetWindowThreadProcessId(owner)[1])=='chrome.exe','window changed')
    check()
    pid=wp.GetWindowThreadProcessId(owner)[1]
    start=time.monotonic()
    target=None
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
            require(re.fullmatch(re.escape(prefix)+r'[\w ()-]*\.xlsx',name,re.I) and not (root/name).is_reserved(),'filename')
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
            if not dialogs and target.is_file() and target.resolve()==target and valid(target):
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
    cli.add_argument('--approved',action='store_true')
    from control import desktop_control
    with desktop_control():print(receive(**vars(cli.parse_args())))
