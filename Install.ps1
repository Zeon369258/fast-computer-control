# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258
# https://github.com/Zeon369258/fast-computer-control | See NOTICE (GPL 7b)
param([switch]$Plan,[switch]$Check)
$ErrorActionPreference='Stop'
$env:PYTHONUTF8='1'
$python=$null
$pyLauncher=Get-Command py.exe -ErrorAction SilentlyContinue
$candidates=@()
if($pyLauncher){
    foreach($ver in @('-3.11','-3.12','-3.13')){
        $exe=& $pyLauncher.Source $ver -c 'import sys;print(sys.executable)' 2>$null
        if($LASTEXITCODE -eq 0 -and $exe){$candidates+=$exe;break}
    }
}
$candidates+=@(Get-Command python.exe -All -ErrorAction SilentlyContinue | Where-Object {$_.Source -notlike '*\WindowsApps\*'}|Select-Object -ExpandProperty Source)
foreach($exe in $candidates){
    if(!$exe -or !(Test-Path -LiteralPath $exe)){continue}
    & $exe -c 'import sys,venv,tomllib,ensurepip;sys.exit(0 if (3,11)<=sys.version_info[:2]<(3,14) and sys.maxsize>2**32 else 1)' 2>$null
    if($LASTEXITCODE -eq 0){$python=$exe;break}
}
if(!$python){throw 'Need Windows x64 Python 3.11 to 3.13 with venv/pip. See AGENTS.md.'}
$mode=if($Plan){'--plan'}elseif($Check){'--check'}else{'--install'}
& $python -B (Join-Path $PSScriptRoot 'install.py') $mode
if($LASTEXITCODE -ne 0){throw 'FCC check or installation did not pass.'}
