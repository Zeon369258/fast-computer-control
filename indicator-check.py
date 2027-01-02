# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Opt-in interactive test. No physical keys, clicks or business data."""
import sys,time,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).parent/'fast-computer-control/scripts'))
import server,indicator as ui,win32gui as g,win32api as api,win32con as c
from native import guard

def action(job):
    r=ui._active
    assert r and len(r.windows)==len(api.EnumDisplayMonitors())
    for h in r.windows:
        assert g.IsWindowVisible(h)
        dc=g.GetDC(h)
        assert g.GetPixel(dc,2,60)==api.RGB(255,136,24)
        g.ReleaseDC(h,dc)
        x,y,_,_=g.GetWindowRect(h)
        assert g.WindowFromPoint((x+2,y+60))!=h
    g.PostMessage(r.windows[0],c.WM_HOTKEY,1,27<<16)
    assert r.cancel.wait(.5)
    guard()
    raise AssertionError('missed stop')

with patch.object(server,'perform',side_effect=action) as work:
    try:server.auto([dict(app='feishu',op='query',foreground=True),dict(kind='status')])
    except RuntimeError as e:assert 'FCC stopped' in str(e),e
    else:raise AssertionError('batch continued')
    assert work.call_count==1 and ui._active is None
    assert not g.FindWindow('FCC_Orange_'+str(os.getpid()),None)
print('Orange pixels, click-through, simulated WM_HOTKEY, batch abort and teardown PASS')
