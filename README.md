# Fast Computer Control

**A Windows Skill and local MCP server for Codex.** Batch repeatable actions, check results, and compare equivalent routes. [English guide](README.en.md)

[下载 v0.4.1](https://github.com/Zeon369258/fast-computer-control/releases/download/v0.4.1/fast-computer-control-v0.4.1-windows.zip) · [安装说明](AGENTS.md) · [使用示例](fast-computer-control/SKILL.md) · [报告问题](https://github.com/Zeon369258/fast-computer-control/issues/new/choose)

在 Windows 上让 Codex 连填六个字段，时间都花在哪里？这个项目把能预先确定的步骤放进一次本地调用，执行后再核对结果。碰到窗口变化、焦点不对或原值不符，先停下来检查。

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

安装器使用当前用户的 CODEX_HOME，默认是用户目录下的 .codex。它在 runtimes/fcc041 创建独立 Python 环境，在 skills 下放置技能，向 AGENTS.md 和 config.toml 合并专属配置，并在 backups 中保存原文件。已有同名自定义版本时会停止。新开 Codex 会话检查工具发现情况。

## 第一次试用

先让 Codex 执行一次无业务数据的状态查询。

> 使用 $fast-computer-control 调用 auto，只检查本地服务版本和会话状态，不打开任何应用。

对应的工具参数如下。

~~~json
{"jobs":[{"kind":"status"}]}
~~~

应返回 0.4.1。安装了 WPS 表格后，还可在新建的独立工作簿里验证四个样本单元格。默认不保存文件。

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
