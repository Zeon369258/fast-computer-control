# SPDX-License-Identifier: GPL-3.0-only
# Fast Computer Control | Copyright (C) 2026 Zeon369258 | See NOTICE
"""Install the local MCP service without requiring a Codex installation."""
import json, os, sys, subprocess, uuid
from pathlib import Path

root = Path(os.environ["LOCALAPPDATA"]) / "FastComputerControl"
home = root / "service"
home.mkdir(parents=True, exist_ok=True)
os.environ["CODEX_HOME"] = str(home)
sys.path.insert(0, str(Path(__file__).resolve().parent))
import install as fcc

def unique(items):
    obj = dict(items)
    if len(items) != len(obj):
        raise ValueError("Duplicate JSON key. Review configuration.")
    return obj

def merge(config, spec):
    if config.is_symlink() or config.resolve() != config:
        raise ValueError("Review linked Claude config")
    prior = fcc.content(config)
    data = json.loads(prior.decode("utf-8-sig"), object_pairs_hook=unique) if prior else {}
    servers = data.setdefault("mcpServers", {})
    if fcc.NAME in servers:
        if servers[fcc.NAME] == spec:
            return
        raise ValueError("Existing FCC entry differs. Merge manually using FCC.json.")
    servers[fcc.NAME] = spec
    config.parent.mkdir(parents=True, exist_ok=True)
    if prior:
        config.with_name("claude_desktop_config.fcc-"+uuid.uuid4().hex+".bak").write_bytes(prior)
    if fcc.content(config) != prior:
        raise RuntimeError("Claude configuration changed")
    fcc.replace(config, json.dumps(data,ensure_ascii=False,indent=2).encode("utf8"))

if __name__ == "__main__":
    fcc.install()
    fcc.verify()
    command = str(fcc.PY)
    server = str(fcc.DEST / "scripts/server.py")
    spec = dict(command=command,args=["-B",server])
    params = dict(mcpServers={fcc.NAME:spec})
    fcc.replace(root/"FCC.json",json.dumps(params,indent=2,ensure_ascii=False).encode("utf8"))
    guide = f"""豆包工作 / 本地 MCP
技能·连接器 → 自定义连接器 → STDIO
名称  {fcc.NAME}
命令  {command}
参数一  -B
参数二  {server}
环境变量留空。两项参数分开添加，不要加引号。只在信任的本机客户端授权。
普通豆包只有在提供本地 STDIO 入口时才能使用。

Claude Code (PowerShell)
claude mcp add --transport stdio --scope user {fcc.NAME} -- '{command.replace("'","''")}' -B '{server.replace("'","''")}'
claude mcp get {fcc.NAME}

连接后先调用 auto，参数 {{"jobs":[{{"kind":"status"}}]}}。不要将本机命令填入远程 URL。
Chrome 宿主操作仅在支持该接口的客户端可用。
"""
    fcc.replace(root/"FCC.txt",guide.encode("utf-8-sig"))
    print("MCP:",root/"FCC.txt")
    if "--claude" in sys.argv:
        merge(Path(os.environ["APPDATA"])/"Claude"/"claude_desktop_config.json",spec)
        print("Claude Desktop configuration saved. Restart Claude Desktop.")
