# 桌面客户端与跨应用核对

使用本机 Windows UI Automation。支持暴露标准控件的客户端。网页仍用现有 Chrome，手机仍用已授权的手机工具。桌面控件读取不会激活窗口或占用剪贴板。

## 每个应用单独配置

经用户授权后，在当前用户的 CODEX_HOME（默认 ~/.codex）下用 fcc-apps.json 指定经核实的本机可执行文件绝对路径。不要覆盖其他配置。示例路径须换成该机实际路径。

    {"feishu":{"exe":"C:\\Example\\Feishu.exe","read":true,"tabs":["消息","工作台"]}}

新增其他程序用独立的小写英文名作为键。飞书和 lark 是 feishu 的别名。缺省拒绝所有程序。省略 read 仅允许匹配，省略 tabs 禁止标签操作。不要登记浏览器、凭据管理器或银行软件。权限文件只留在本机。inspect 的窗口计数权限不授予内容读取权限。

## 操作顺序

1. auto 单独传 {"jobs":[{"kind":"app","app":"feishu","op":"locate"}]}。仅处理可见且未最小化的顶层窗口。多窗口时按已核实的窗口和进程选择，不能猜测。后续每次把返回的 window 和 pid 带上。
2. 先 match，terms 是同一可见控件内必须同时包含的字面量。例如 {"kind":"app","app":"feishu","window":123,"pid":456,"op":"match","terms":["日本站","广告费"]}。只返回数量。控件缺失、列表虚拟化或文字分散时，零命中不能证明业务记录不存在。
3. 仅在允许阅读该内容的任务中改用 read。只返回唯一命中且不超过 512 字的控件名称。排除密码、输入框和屏幕外控件。禁止读取不相关内容。脱敏后再交给其他应用。
4. tabs 仅返回事先允许的可见标签及选中状态。需要且获准导航时，确认前台、账号和原标签，再用 op=tab、before=当前标签、target=目标标签、armed=true。只调用标准 SelectionItem 并回读。无通用点击、审批、发送、删除或转账。失败时先核实状态，不重放。
5. 手机工具先核实设备和应用，在本地提取允许使用的业务字段。用桌面端返回的可见结果独立逐项核对日期、币种、金额、单号和状态。禁止用单个词或相同金额证明同一笔业务。跨应用交接由调用方完成，禁止把窗口绑定或设备在线记作核对完成。仅经授权的结果才可以传给 kind=wps 的 rows 写入隔离临时表并核验 verified。

如果旧会话未列出 app_ops，先检查已安装版本，使用新会话或已核实的本地 FCC 服务。应用不支持 UIA 时说明缺失能力，不擅自扩大应用权限。

## 0.6.7 选路径与交接

用 auto 执行下列 jobs。catalog 可省略 app 列出全目录，或传 group 为 native、office、social、commerce、creative。进程名和站点域名是识别提示，不能证明已安装、已登录或有权限。自定义程序仍可在本机配置，无需修改目录。窗口计数仅对已有进程提示的应用生效，含最小化窗口。定位和读写需要可见且未最小化的目标。

    {"jobs":[{"kind":"catalog","app":"钉钉"},{"kind":"catalog","app":"企微"}]}
    {"jobs":[{"kind":"app","app":"feishu","op":"survey","window":123,"pid":456}]}

survey 只返回可见控件类型及数量。对已经核实的 Windows 程序，在对应本机配置内可另设 field_ids、search_ids、scroll_ids 三个字符串数组。只登记经授权的稳定 AutomationId，不登记凭据、消息编辑或提交控件。三者默认均为空。操作均带 locate 返回的 window、pid 及 control_id。field 另需 read 为 true。search 仅向已确认空白的前台搜索框写入单行 value，传 before 为空字符串和 armed 为 true，不模拟回车。只用于允许即时搜索的输入框，某些软件会边输入边联网。position 获取滚动百分比字符串，scroll 传原字符串 before、direction 为 up 或 down、armed 为 true，前台滚动一步并核实方向。结果不明先检查，禁止重放。

    {"jobs":[{"kind":"capture","armed":true,"sources":[{"app":"feishu","window":123,"pid":456,"terms":["工作台"]},{"app":"wechat","window":789,"pid":321,"terms":["通讯录"]}]}]}

示例编号仅为占位。capture 顺序读取 1 至 12 个已绑定的唯一文字控件。全部成功才写入当前 FCC 的临时表，覆盖上次临时区域，不会保存或对外发送。遇多条匹配、超长文本和公式型内容停止。仅适用于允许汇总的非敏感文字。

    {"jobs":[{"kind":"reconcile","left":[["001","2026-12-01","JPY",200]],"right":[["001","2026-12-01","JPY",200]]}]}

调用方本地整理来源，保留单号字符串和前导零。输入顺序为业务唯一键、同口径日期、三位大写币种、最小货币单位的整数金额。两侧各 1 至 10000 行。不推测汇率、日期或拆单关系。按键统计相等、不同、重复和单边缺失，返回从零开始的行索引，最多 100 组异常、每组每侧 10 行。truncated 表示明细有省略。结果只说明所给字段是否相同，无法证明来源真实性或报销状态。

### 社媒和办公网站

单独调用 {"jobs":[{"kind":"chrome","app":"小红书"}]}。按 CHROME.md 导入已核实的本机模块 fcc 并复用已授权的 tab。绑定前人工核实完整域名、账号和页面用途。只在已有业务授权内使用，不能仅凭域名决定操作。样例中的定位器和 verifyAccount 由调用方依据当下可见页面提供。

    const pin = await fcc.siteScope(tab, "小红书")
    const result = await fcc.readSite(tab, pin, {
      app:"小红书", guard:verifyAccount, rows:visibleRows,
      fields:{title:observedTitleSelector, count:observedCountSelector}, limit:25
    })

guard 在前后都要复核可见账号并返回严格 true。仅读取渲染出来的行，每行各列必须唯一，每次至多 100 行、12 列。禁用凭据及私密内容。对站点只提供域名绑定和通用控件操作，页面升级后需重核选择器。结果可由调用方核实后传给 WPS 或 reconcile，禁止跨账号自动搬运。未获授权不发布、发送、关注或点赞。
