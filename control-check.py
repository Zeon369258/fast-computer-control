# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
import subprocess,sys
sys.path.insert(0,'fast-computer-control/scripts')
from control import desktop_control
code="""from control import desktop_control
with desktop_control():print('entered')"""
def run():
    return subprocess.run([sys.executable,'-B','-c',code],cwd='fast-computer-control/scripts',capture_output=True)
with desktop_control():
    p=run()
    assert p.returncode and b'desktop occupied' in p.stderr and not p.stdout
assert run().stdout.strip()==b'entered'
print('competing desktop process blocked and released')
