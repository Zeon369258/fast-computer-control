# FCC 多客户端安装

[下载 Windows x64 安装器](https://github.com/Zeon369258/fast-computer-control/releases/latest/download/FCC-Install.exe) · [SHA-256](https://github.com/Zeon369258/fast-computer-control/releases/latest/download/FCC-Install.exe.sha256)

先核对来源和摘要。安装器未签名。双击，在窗口里勾选你要用的客户端，点击「安装并验证」。现有的 Python 3.11–3.13 x64 优先，找不到时从 [Python NuGet 包](https://www.nuget.org/packages/python/3.13.17) 下载约 15 MB，核对固定摘要后放到当前用户的 %LOCALAPPDATA%\FastComputerControl。请保留该目录。不改系统 PATH。还会联网安装 Python 依赖，实际下载量大于安装器体积。需 Windows x64 和 .NET Framework 4.8。客户端、Chrome、WPS 需另行安装。

## 选哪个

- **Codex** 会将技能、规则与 MCP 合并到 CODEX_HOME 或当前用户的 .codex，完成后新开会话。
- **豆包工作** 勾选本地 MCP，完成后打开 FCC.txt。若客户端有「技能·连接器」中的自定义连接器，选 STDIO，把说明中的命令、两个参数分别填入，环境变量留空。具体界面以版本为准。[第三方操作记录](https://zhimayuandi.com/blog/doubao-custom-mcp-connectors/)。普通豆包未确认提供此功能，只有远程 URL 输入框时请停止，不要将本机服务暴露到公网。
- **Claude Desktop** 勾选对应项。安装器按[本地 MCP 指南](https://modelcontextprotocol.io/docs/develop/connect-local-servers)合并 %APPDATA%\Claude\claude_desktop_config.json，已有配置先在同目录备份。遇到同名不同配置停止。完全退出后重新打开客户端。采用其他配置目录的发行版需要通过开发者设置手动合并 FCC.json 中的条目。
- **Claude Code** 勾选本地 MCP。把 FCC.txt 中生成的 claude mcp add 命令复制到 PowerShell 执行，再用 claude mcp get fast-computer-control 检查。[官方接入说明](https://code.claude.com/docs/en/mcp)。

通用配置文件位于 %LOCALAPPDATA%\FastComputerControl\FCC.json，同目录有 FCC.txt。独立服务不需要 Codex。只在信任的客户端授权，先用 auto 调用 {"jobs":[{"kind":"status"}]}。MCP 工具可发现不代表客户端具备 Codex 专用 Chrome 标签宿主。未对豆包和 Claude 进行真实客户端端到端验收。

## 构建与验收

在 Windows 仓库根目录执行 python installer/build.py v0.6.3，再执行 python installer/check.py。版本号必须与 install.py 一致。检查脚本使用临时目录和最小 PATH，联网验证自动下载、独立 MCP 握手、模拟配置合并、补齐依赖与 Codex 安装。构建产物 FCC-Setup.exe 在后续发布时也以 FCC-Install.exe 名称提供。原 v0.6.3 的 FCC-Setup.exe 是旧版，请选 FCC-Install.exe。

无人值守参数 --install 安装 Codex，--mcp 安装独立服务并生成配置，--claude 另合并 Claude Desktop 配置。--plan 和 --check 仅检查 Codex，不会引导下载 Python。
