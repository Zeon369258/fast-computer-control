# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
from contextlib import contextmanager
import win32event,win32api

@contextmanager
def desktop_control():
    handle=win32event.CreateMutex(None,False,r'Local\FastComputerControl-Desktop-v1')
    try:
        result=win32event.WaitForSingleObject(handle,0)
        if result==128:
            win32event.ReleaseMutex(handle)
            raise RuntimeError('FCC: previous owner exited, verify state')
        if result!=0:
            raise RuntimeError('FCC: desktop occupied, verify before retry')
        try:yield
        finally:win32event.ReleaseMutex(handle)
    finally:win32api.CloseHandle(handle)
