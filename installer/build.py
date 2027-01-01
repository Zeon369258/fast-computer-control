# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Build from tracked files only. Pass the expected release tag."""
import hashlib, os, re, subprocess, sys, tempfile, zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
os.chdir(root)
tag = sys.argv[1]
if not re.fullmatch(r'v\d+\.\d+\.\d+', tag) or "VERSION='"+tag[1:]+"'" not in Path("install.py").read_text("utf8"):
    raise SystemExit("Tag and installer version must match")
dist = root / "dist"
dist.mkdir(exist_ok=True)
exe = dist / "FCC-Setup.exe"
csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
files = subprocess.check_output(["git","ls-files","-z","--","fast-computer-control"]).decode().strip("\0").split("\0")
with tempfile.TemporaryDirectory() as temp:
    archive = Path(temp)/"payload.zip"
    with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name in files + ["install.py","skill.sha256","LICENSE","NOTICE"]:
            z.write(name)
        z.write("installer/clients.py","clients.py")
    ver = Path(temp)/"version.cs"
    ver.write_text('[assembly:System.Reflection.AssemblyVersion("'+tag[1:]+'.0")]')
    subprocess.run([str(csc),"/nologo","/optimize+","/platform:x64","/codepage:65001",
        "/r:System.Windows.Forms.dll","/r:System.Drawing.dll","/r:System.IO.Compression.dll","/r:System.IO.Compression.FileSystem.dll",
        "/resource:"+str(archive)+",fcc.zip","/out:"+str(exe),"installer\\Setup.cs",str(ver)],check=True)
    home = Path(temp)/"isolated"
    home.mkdir()
    env = dict(os.environ,CODEX_HOME=str(home))
    subprocess.run([exe,"--plan"],env=env,check=True)

    if list(home.iterdir()): raise RuntimeError("Preview changed user configuration")
digest = hashlib.sha256(exe.read_bytes()).hexdigest()
print(exe.stat().st_size, digest)
(dist/"FCC-Setup.exe.sha256").write_bytes((digest+"  FCC-Setup.exe\n").encode())
