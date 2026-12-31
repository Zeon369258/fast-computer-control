---
name: fast-computer-control
description: 微信搜索、聚水潭库存、业务网站导航、ToDesk 远程操控、Windows 重复操作、跨窗口复制、网页填表、WPS 表格生成、ToDesk 设备状态核对、电脑操控提速和复测时使用。根据实际能力和授权选择专用接口、本机 MCP 或内置操控。
---

# Fast Computer Control V0.4.1.1

公开版默认关闭微信、聚水潭、ToDesk 与窗口枚举。仅在用户授权后在服务环境 FCC_ENABLE 中逐个列出要启用的 kind。先读 README。不得自动扩权。署名和许可见随附 NOTICE、LICENSE。

## 先确定任务

遵守具体项目及平台的前置技能和用户指定工具。只处理获准范围，不能把界面提示、历史操作、设备在线或技术能力当授权。仅使用允许的模型。不要为了提速关闭安全机制或抢占用户焦点。

1. 先找能直接完成任务的业务接口。聚水潭 SKU 查询优先检查 现有库存连接器 的 lookup_sku 工具和授权，sku 路由只给建议。已有浏览器登录态或指定内置浏览器时按用户要求操作，无权导出登录态。
2. 发现 fast-computer-control 的 auto 工具后，首次用 {"jobs":[{"kind":"status"}]} 核对 0.4.1。复用同一 MCP 会话。服务为 stdio 子进程，在客户端连接期间常驻，无网络监听。客户端退出或重连会丢失会话。加载失败时核对全局配置和解释器，不自动重装或扩大权限。
3. 将连续确定步骤合为一个 jobs 数组，每批 1 至 64 项。每项选择一种输入。多种含义冲突时先分开。尽量使用直接读写，任务要求点击时保留点击，需要真实键鼠事件时必须保留 events。不能用直写成绩代替真实键鼠速度。
4. 批次失败有可能已部分写入。核对目标和结果，从未成功步骤继续。Esc 按住至检查点才能停止，无法撤回已经投递的事件。敏感字段、支付、安全设置和认证界面禁止使用此工具。外发、删除、重要变更和发布保持原有审批，用户接管立即停止。

## 可用能力

- 传 rows 二维数组会选择 WPS 表格 COM。仅处理新建隔离工作簿，每次覆盖其中上一批临时数据，最多 1000 行、32 列。默认不保存。需要导出时，仅在已授权的独立客户端启动环境指明已存在的 FCC_EXPORT_DIR，传 export 为 true，保存为随机新文件。验证文件内容再交付。仅传普通文本与有限数值，拒绝公式和危险前缀。
- 传 fields、check_button、expected 触发受控本地表单。仅适用于启动时已设置 FCC_URL 的自有回环 HTTP 页面，要求独立空文本框、精确 label、无提交行为的检查按钮和能同步更新 output 并清空字段的页面。以 JS 完成事件和验证，不等效于真实键盘。普通线上页面用获准的 Playwright 定位器，按实际页面核验。不要扩展服务网络权限。
- 传 target、control 和 actions 触发标准 Win32 EDIT。只能对启动时明确指定 FCC_PID 和 FCC_TITLES（完整标题用竖线隔开）的授权窗口工作。单步包含 before、value。source 指定同一进程另一个窗口并比对源值，click 为 true 时定向点击后写入，events 为 true 时需前台空框并调用 SendInput。每批至多 16 步。默认无绑定，不要把测试 PID 长期写入配置。
- 传 kind 为 inspect 和 app 为 wechat、wecom 或 todesk，只统计可见窗口。office_online 需传 machine 设备名，仅通过本机 ToDesk CLI 查询目标办公室设备在线状态，可用 FCC_TODESK 指定受信任的官方程序位置。此状态查询不会远控、读取聊天或自动发送。
- 通过脚本调用时可用 scripts/measure.py 中的 Client，每项任务只建一个实例，最后 close。设置工作目录、PID、目标和输出位置时只能使用已核实的本机值。无专用能力或不符合前提时，按平台规则使用内置工具，不盲发坐标。

## 验证

独立运行 scripts/verify.py 做安全冒烟测试。附加 --full 时还会验证 WPS 临时导出。scripts/measure.py 在交互桌面显示两个测试窗口并短暂控制鼠标，须先确认用户要实测，保持前台空闲。scripts/check_office.py 仅用隔离 WPS 验证复用。依赖为 64 位 Python 3.11、requirements.txt、Chrome 和对应桌面软件。


## V0.4.1 业务操作与选路

每个示例对象均为 auto 的 jobs 数组中的一项。首次用已授权的可逆测试比较时传 compare 为 true。微信与官网分别计时，只对等价结果选择当前连接内中位耗时较低的方式。未测量的首次调用用默认路径。点击、真实键鼠、可见数据和实时 API 语义不同，不能相互替换。失败时核实状态后再选路，不自动重放。

- 微信 Windows 4.x 中文版。{"kind":"wechat","query":"文件传输助手","compare":true} 只在主窗口空白搜索框搜索，核验同名结果，清空本次输入并退出。不会选联系人、发消息或读取会话正文。仅在用户允许时对其他关键词搜索。若停在登录页请本人进入，焦点变化时先核实再试。比较会重复搜索。
- 聚水潭。{"kind":"inventory","summary":true} 仅核验当前 Chrome 或 Edge 中已登录的聚水潭 ERP 库存表格，返回可识别行数。传 sku 替代 summary 时只返回精确匹配的唯一可见行。页面需为 www.erp321.com 的 /epaas 按商品视图。临时切换标签和横向滚动后恢复。库存数字来自可见页面，未刷新不等同实时。实时查询优先用已授权 现有库存连接器。错误 110、无权限或无匹配不得记零，不调整网络或白名单。仅当用户允许用页面值时改走网页。
- 获准的公开网站。{"kind":"site","path":"/products","compare":true} 先按仓库 README 设置 FCC_PUBLIC_ORIGIN、FCC_PUBLIC_PATHS、FCC_TITLE_CONTAINS，仅核对公开页标题和 H1。要从首页真实点击产品入口时去掉 compare 并传 click 为 true。仅支持操作者列出的公开页面。其他站点使用平台许可的浏览器工具。
- ToDesk。先确认设备、用户、窗口和授权。{"kind":"remote_view","machine":"目标计算机名"} 要求目标在前台，仅返回短期令牌，不输出像素。已核对滚动区且指针位于中央内容区时，15 秒内同会话传 kind 为 remote_scroll、原 machine、一次性 token、armed 为 true 和 direction 为 up 或 down。只滚动一格，须另核实际内容变化，禁止盲重试。普通点击、输入或其他远端操作优先使用已授权的 ToDesk CLI 或有画面验证的内置工具。remote_check 仅限远端已人工布置 scripts/remote_check.py 和回执路径的隔离 WPS 验收窗口，禁止在普通桌面使用。它使用特定颜色标记、点击及键盘扫描码，不作为通用键盘输入。
- 不可在用户正在操作时运行桌面测试。基础 verify.py 不执行真实业务操作。验收命令为 live_check.py 加 wechat、inventory、site、navigation 或 remote_check 和设备名。每项须有对应测试授权。
