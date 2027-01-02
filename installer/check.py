# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
import tempfile,subprocess,json,os,sys
from pathlib import Path
with tempfile.TemporaryDirectory() as td:
 t=Path(td).resolve()
 env=dict(os.environ,LOCALAPPDATA=str(t/'local'),APPDATA=str(t/'roaming'),CODEX_HOME=str(t/'codex'),PATH=os.environ["SystemRoot"]+r'\System32',TEMP=td,TMP=td)
 cfg=t/'roaming/Claude/claude_desktop_config.json'
 cfg.parent.mkdir(parents=True)
 cfg.write_text('{"sample":true}')
 def run(mode):
  subprocess.run([str(Path("dist/FCC-Setup.exe").resolve()),mode],env=env,check=True,timeout=155)
 run('--claude')
 root=t/'local/FastComputerControl'
 spec=json.loads((root/'FCC.json').read_text())['mcpServers']['fast-computer-control']
 data=json.loads(cfg.read_text())
 assert data['sample'] and data['mcpServers']['fast-computer-control']==spec and len(list(cfg.parent.glob('*.bak')))==1
 assert not (t/'codex').exists()
 req=[('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test','version':'1'}}),('notifications/initialized',{}),('tools/list',{}),('tools/call',{'name':'auto','arguments':{'jobs':[{'kind':'status'}]}})]
 wire=''.join(json.dumps(dict(jsonrpc='2.0',method=m,params=p,**({} if i==1 else {'id':i})))+'\n' for i,(m,p) in enumerate(req))
 r=subprocess.run([spec['command'],*spec['args']],env=env,input=wire.encode(),stdout=subprocess.PIPE,check=True,timeout=40)
 results=[json.loads(l)['result'] for l in r.stdout.splitlines()]
 assert len(results[1]['tools'])==4 and '0.6.9' in str(results[2])
 print("STDIO handshake + 4 tools + status PASS",flush=True)
 assert Path(spec['command']).resolve().is_relative_to(t.resolve())
 subprocess.run([spec['command'],'-m','pip','uninstall','-y','comtypes'],env=env,check=True)
 run('--mcp')
 subprocess.run([spec['command'],'-c','import comtypes'],env=env,check=True)
 print('Missing dependency repaired')
 run('--install')
 run('--check')
 print('PASS no Python on PATH + isolated Codex and MCP')
