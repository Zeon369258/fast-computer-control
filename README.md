# Fast Computer Control

**[下载最新版 Windows 轻量安装程序](https://github.com/Zeon369258/fast-computer-control/releases/latest/download/FCC-Install.exe)** · [SHA-256](https://github.com/Zeon369258/fast-computer-control/releases/latest/download/FCC-Install.exe.sha256) · [全部版本](https://github.com/Zeon369258/fast-computer-control/releases)

Windows x64 用户双击 FCC-Install.exe，选好客户端，点「安装并验证」。无需预装 Python，首次需要联网。安装器未签名，请核对校验值。使用豆包工作、Claude Desktop 或 Claude Code 时无需安装 Codex。[客户端接入与限制](installer/README.md)。

**A Windows Skill and local MCP server for Codex.** Batch repeatable actions, check results, and compare equivalent routes. [English guide](README.en.md) · [历次更新与速度对比](CHANGELOG.md)

[下载 v0.8.0](https://github.com/Zeon369258/fast-computer-control/releases/download/v0.8.0/fast-computer-control-v0.8.0-windows.zip) · [安装说明](AGENTS.md) · [使用示例](fast-computer-control/SKILL.md) · [报告问题](https://github.com/Zeon369258/fast-computer-control/issues/new/choose)

## 每个月都要查一遍的账，能不能教一次就够了？

第一次，你告诉 AI 去哪里查、按什么核对、结果放在哪张表。FCC 在你的 Windows 电脑上跑通这些步骤，记下验证过的做法。下次带上新账单，它重新读数并核对，少走重复的路。

**[跟着两笔样例，学会第一次执行和第二次复用](使用指南.md)**

## V0.8.0 更新

- 工作流可以跨对话复用。重复执行要提供新数据，检查账号和授权，任何一步没有核实就停止。
- 飞书中文付款申请支持一次接管连续读多张详情。先按本机允许的组织和表单核对，找不到唯一匹配时回查搜索结果。按 Esc 停止。
- 对账示例可把本次的计算结果直接写入 WPS 隔离表并回读。公司专属 PDF 格式和报表规则另行适配。[实测与限制](CHANGELOG.md) · [工作流接口](fast-computer-control/WORKFLOW.md)

## V0.7.0 更新

已授权的飞书查询明确返回零条时，FCC 可以接着查客户端。需要占用桌面时先显示橙色边框，按 Esc 停止本批。详见[启用条件与限制](fast-computer-control/APPS.md)。

## V0.6.9 更新

飞书查消息、查审批优先用已授权的用户接口。Excel 等应用可接宿主的只读 MCP，WPS 用隔离表。默认不会为搜索切到飞书前台。已有接口权限和当前账号决定能看到哪些记录。详见[后台操作](fast-computer-control/APPS.md)。

## V0.6.8 更新

[应用适配与跨应用核对](fast-computer-control/APPS.md) 可以判断窗口状态、识别当前可用控件、在已授权的飞书搜索结果中读取匹配卡片，并把本地整理的记录分表写入独立 WPS 工作簿。对账只给出金额组合候选，仍需核对凭证。

新增 [应用目录与跨应用示例](fast-computer-control/APPS.md)。支持按已授权控件读取原生字段、填写搜索框和分步滚动，按站点核对现有 Chrome 标签。跨应用可汇总到 WPS 隔离表，或逐笔比对两组记录。目录只提供路由提示，实测范围见 [更新记录](CHANGELOG.md)。

[Windows 客户端](fast-computer-control/APPS.md) 支持按授权程序定位窗口、匹配可见文字、读取唯一结果和切换指定标签。首次使用需要单独配置应用。

报表支持整表 CSV 保存和行数检查，实测范围见 [更新记录](CHANGELOG.md)。浏览器按标签防冲突。桌面 MCP 使用 Windows 互斥量。遇到占用立即返回，由调用方复核后续办。报表增加分页核对和 Windows 另存为助手，见 [Chrome 操作说明](fast-computer-control/CHROME.md)。

### 复用正在用的 Chrome

在已授权的 Chrome 标签里批量读取、填表、选择、悬停、滚动、点击并回读。支持按原图匹配带复选框的图库，以及单独授权的文件选择。浏览器内完成，模块不调用系统键鼠，不取登录凭据，不另开调试端口。操作仍会改变目标页面，遇到验证、接管、结果不明就停。

需要支持本地模块的 Codex Chrome 宿主。单独调用 auto 的 chrome 任务只会返回模块地址与 executed=false。以模块动作回执和页面结果为准。支持未修改的 0.6.4 至 0.6.6 升级，保留各机配置。详见[现有 Chrome 指南](https://github.com/Zeon369258/fast-computer-control/blob/v0.8.0/fast-computer-control/CHROME.md)。

后台图库选图会临时请求浏览器持续绘制，滚到目标图再点击。已有录屏或不允许此请求时设置 position:false。本机测试中，9 次选图确认全部低于 1 秒，最慢 872 毫秒，中位数从 732 毫秒升至 830 毫秒。第 10 次在图库加载时遇到人工验证，未进入选图。完整流程中位数为 2.57 秒。详见[重复任务与跨应用示例](fast-computer-control/WORKFLOW.md)。[查看样本、超时和计时范围](CHANGELOG.md)。

## V0.5 会在什么时候接手？

你可以直接说“帮我在 WPS 新建一张临时表，写入两行数据，再核对格数”。安装器把优先顺序写入当前用户的规则。新任务先遵守指定工具和平台要求，能直接用已获授权的业务接口就先用。需要界面操作时优先尝试本地 MCP 的 auto。这个顺序由 Codex 根据任务判断，无法保证每次命中。旧对话可能仍在使用旧进程。

核对调用记录时，查看 auto 的业务结果及 trace。仅查询 status 或 capabilities 不能证明执行成功。ms 是服务内耗时，不含模型思考、审批和工具启动。可选环境变量 FCC_LOG_DIR 指向本机私有目录，最多保留当前和上一份约 1 MiB 的路径与耗时日志。不要把日志目录放进仓库。

标准 Win32 EDIT 新增控件定位、定向点击、拖选、按行滚动和选区快捷键。启动前需绑定进程、完整窗口标题和控件编号。仅 input 使用真实键鼠。焦点改变、原文不符、审批失败或写入结果不明时，停止并核对。详见 [适用边界](fast-computer-control/SKILL.md)。

## 从一次失败说起

一次远程测试中，鼠标点进了输入框，数字却没出现在另一台电脑上。我们换成键盘扫描码，并让远端 WPS 写入再读回 20 个样本单元格。直到远端确认结果，测试才算通过。

这也是项目判断速度的原则。要读取网页标题，可以比较 HTTPS 和浏览器。要验证按钮能否点开，就必须实际点击。把直接读网页的时间当作点击速度，会得出错误结论。

## 安装

需要 Windows x64、Codex、Python 3.11 至 3.13 x64、venv、pip 和可用的 Python 包源。下载上方 ZIP，解压后可将下面这句话和压缩包一起交给 Codex。

> 先读 AGENTS.md、LICENSE 和 NOTICE，检查本机环境及安装计划。保留原规则，安装到当前用户的 Codex，验证 Skill、MCP 和版本，给我回执。不要登录业务账号或自动打开可选权限。

也可在解压目录用 PowerShell 执行。先看计划，再决定是否安装。

~~~powershell
.\Install.ps1 -Plan
.\Install.ps1
.\Install.ps1 -Check
~~~

安装器使用当前用户的 CODEX_HOME，默认是用户目录下的 .codex。它在 runtimes/fcc080 创建独立 Python 环境，在 skills 下放置技能，向 AGENTS.md 和 config.toml 合并专属配置，并在 backups 中保存原文件。已有同名自定义版本时会停止。新开 Codex 会话检查工具发现情况。

## 第一次试用

先让 Codex 执行一次无业务数据的状态查询。

> 使用 $fast-computer-control 调用 auto，只检查本地服务版本和会话状态，不打开任何应用。

对应的工具参数如下。

~~~json
{"jobs":[{"kind":"status"}]}
~~~

应返回 0.8.0。安装了 WPS 表格后，还可在新建的独立工作簿里验证四个样本单元格。默认不保存文件。

~~~json
{"jobs":[{"rows":[["Sample A",12],["Sample B",18]]}]}
~~~

| 任务 | 可用方式 | 限制 |
|---|---|---|
| 标准 Windows 文本框 | 直接读写、跨窗口复制、定向点击或 SendInput | 启动时绑定 PID、标题和控件。自绘界面不适用 |
| WPS 表格 | COM 批量写入并回读 | 只操作新建的临时工作簿，导出需指定目录 |
| 公开网站 | 比较标题和 H1，或从首页点击目标链接 | 仅受信任 HTTPS 域名和允许的路径 |
| 微信 Windows 客户端 | 搜索并退出，比较快捷键和定位点击 | 不发送消息，界面版本变化可能导致失败 |
| 聚水潭 | 核对已登录浏览器中的可见库存行 | 不刷新、不写 ERP，表格值可能过时 |
| ToDesk | 目标状态、受控滚动和配套测试窗口 | 远程验证需要两端准备，不提供任意远端命令执行 |

## 可选配置与安全

服务通过 stdio 在客户端会话内复用。只有执行方明确允许时才启用额外适配器。以下示例适用于你有权测试的公开网站。将示例值替换成实际值，添加到对应 MCP 服务配置中。重启该 MCP 会话后生效。

~~~toml
[mcp_servers.fast-computer-control.env]
FCC_PUBLIC_ORIGIN = "https://example.com"
FCC_PUBLIC_PATHS = "/"
FCC_TITLE_CONTAINS = "Example"
~~~

~~~json
{"jobs":[{"kind":"site","path":"/","compare":true}]}
~~~

比较会重复读取。两条路径返回的标题和 H1 一致时，才采用较快方式。后续调用复用当前会话的测量结果。对结果随时间变化的页面，请人工判断能否比较。无测速数据时使用默认路径。

多个静态站点可在同一个 MCP 环境表里添加以下 TOML 行，域名、路径、标题片段均需自己核准。

~~~toml
FCC_SITES = '{"https://example.org":{"paths":["/"],"title":"Example Domain"}}'
~~~

用 `{"jobs":[{"kind":"web","url":"https://example.org/","links":true}]}` 核对标题、H1 和名单内的链接。浏览器只取批准的 HTML 文档，关闭页面脚本，拒绝重定向，不支持登录态和依赖脚本渲染的页面。普通标题读取仅在 HTTPS 超时或连接中断时允许自动改用浏览器读一次。点击、写入、页面校验失败均不自动重放。

微信、库存、窗口枚举、设备状态和远程测试默认关闭。按需在同一环境配置中设置 FCC_ENABLE，例如仅启用微信搜索时填 "wechat"。可用名称为 wechat、inventory、inspect、office_online、remote_view、remote_scroll 和 remote_check。不要一次全开。详见 [Skill](fast-computer-control/SKILL.md)。

**不要让桌面输入与人工操作同时进行。** 按住 Esc 可在下一检查点停止，已经执行的步骤不会自动撤销。不要向工具提交密码、验证码或私密数据。网站过滤器不能代替安全沙箱。已有账号的页面操作可能触发平台自身记录，请按实际授权使用。

## 如何复测

用安装后的独立 Python 运行技能目录下的 scripts/verify.py 做基础检查。scripts/measure.py 需要 Chrome、可交互的桌面和空闲的回环端口 49731，会临时显示测试窗口并移动鼠标。脚本输出原始时间，首轮与热运行分开看。

早期内部测试用同一客户端分别跑了 16 轮。去掉首轮后，六字段本地表单的中位数从 50.29 毫秒降至 3.80 毫秒，真实键鼠从 37.89 毫秒降至 25.67 毫秒。两组分别对应 v0.1 和 v0.2，计时包含结果校验，不含模型推理。这是单台电脑的历史样本，不代表公开版在你的电脑上的速度。

欢迎提交能复现的失败案例，尤其是不同 Windows 缩放比例、输入法和客户端版本下的差异。请先看 [贡献说明](CONTRIBUTING.md) 和 [安全说明](SECURITY.md)。

## 许可与出处

本项目采用 [GNU GPL v3.0 only](LICENSE)，另有 [NOTICE](NOTICE) 所列第 7(b) 条署名保留要求。公开分发本项目代码或包含相关代码的修改版时，须保留指定的项目名、作者和来源。请一并附上许可文件和 NOTICE，标明修改，并履行适用的源码提供义务。

公开介绍、教程、视频或演示请注明出处，可直接复制下行。

> Fast Computer Control · Zeon369258 · https://github.com/Zeon369258/fast-computer-control

独立生成且未包含受许可材料的成果不因使用本工具而自动受 GPL 约束。本项目与所提及的平台无官方隶属关系。

## 联系方式 · Contact

想交流使用经验或洽谈合作，欢迎私信我：[X @PreacherZAI](https://x.com/PreacherZAI) · [Instagram @preacherzai](https://www.instagram.com/preacherzai/)。

安装问题和功能建议请提交到 [GitHub Issues](https://github.com/Zeon369258/fast-computer-control/issues)。如发现安全漏洞，请按[安全说明](SECURITY.md)私下报告。
