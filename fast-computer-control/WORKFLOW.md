# 从一次操作到重复任务

## Windows 工作流 0.8.0

以下每行都是 auto 的参数。示例需要本机 WPS，使用金额最小单位，结果差额依次为 0 分、700 分。用户说“练习对账”时用固定 scope 练习对账，实务用本机独立的账号别名与业务名组合。

~~~json
{"jobs":[{"kind":"workflow","scope":"练习对账","steps":[{"kind":"ledger","left":[["A",1000,null],["B",2000,null]],"right":[["C",21000,3000]],"currency":"USD","base":"CNY","rate":"7"},{"kind":"ledger_sheet","armed":true,"export":false}]}]}
{"jobs":[{"kind":"workflow","op":"recall","scope":"练习对账"}]}
{"jobs":[{"kind":"workflow","op":"reuse","scope":"练习对账","recipe":"替换为上一步唯一匹配的编号","inputs":[{"left":[["A",1000,null],["B",2100,null]],"right":[["C",21000,3100]],"currency":"USD","base":"CNY","rate":"7"},{"armed":true,"export":false}]}]}
~~~

同一 scope 和步骤结构也可重新传完整 steps。memory.phase 为 learn 或 reuse，memory.ms 为本次各步毫秒数。只在全批成功后写入当前用户 CODEX_HOME/fcc-routines。只读路径先核验结果一致，随后按近五个成功样本中位数选用。变慢时重新比较。记录只供排序和恢复步骤，不赋予授权。inputs 逐步传新参数，禁止传入 kind、app 或 op 覆盖步骤。支持 ledger、reconcile、只读 app、approvals 和末步 wps、workbook、ledger_sheet。ledger_sheet 只接前一步 ledger，在 WPS 写入本次汇总。导出需要已授权 FCC_EXPORT_DIR。不同账号与任务不得共享 scope。

### 飞书中文付款申请

只读取本机已授权应用。先按 APPS.md 核对 exe、read、搜索按钮并取得本人前台许可。在本机 fcc-apps.json 的 feishu 对象中添加 approval_workflows 数组，每条包含实际 tenant、title、query、terms 四个字段。下面是虚构示例，禁止把实际配置放进公共仓库。

~~~json
{"jobs":[{"kind":"workflow","scope":"demo-team-payments","steps":[{"kind":"approvals","tenant":"示例公司","title":"付款申请（示例部门）","query":"项目甲","terms":["服务费"],"count":2,"armed":true,"foreground":true}]}]}
~~~

只支持此布局的人民币付款详情。每次先核实头像菜单中的组织，必须与本机配置和本轮请求一致。不会自动切换组织。count 是这次核实的应读数量，变动先复查。现有等值查询可刷新，其他输入保留。先核实已加载的搜索卡片，必要时展开审批搜索更多，再按部门、编号、金额和事由核对每张详情。附件仅提取名称，可能有未加载的记录，不能由此确认付款。暂停让路仅在同一目标窗口恢复，已提交给应用的动作不能撤销。授权不符、结果变化、Esc 或输入焦点变化即停，不重放。无前台授权时不要传此步骤。

## Chrome 工作流


同一任务在同一授权范围内使用一个 workflow 对象。按动作、目标应用、页面布局、账号与结果校验方式分组，输入值作为参数。范围变了重新绑定。首次执行记录分段耗时，第二项开始前暂停派发，检查环境、可用路线和上次结果。每个新项目最多执行一条写入路径。多个等价且已批准的实现各取得样本后，按最近五个成功样本的中位数逐步选路。异常变慢会进入重新评估。没有为速度重放已执行写入。多路线的已核验时间可跨会话复用，受下方记忆范围限制。

## 构建工作流

通过 auto 的 chrome 绑定获取本地模块。在已授权宿主中导入，先核对两个标签和业务权限。以下是仓库内的本地演示，不能套用到生产站点。用已安装的 FCC Python 在解压目录运行 workflow-demo.py，服务仅监听回环地址 49619。它只接受预定的 1 到 9 的样例序号，逐项写入独立 WPS 临时工作簿，回读后进入内存 SQLite，退出时关闭工作簿。打开同一 Chrome 的 /entry 和 /review 两个本地页。完成后在运行目录创建 demo.stop 或等待五分钟。不要暴露服务给局域网。

~~~js
const scope = {};
const form = fcc.scope(entry, 'http://127.0.0.1:49619/entry');
const result = fcc.scope(review, 'http://127.0.0.1:49619/review');
const flow = fcc.workflow({scope, guard:checkCurrentContext, steps:[
  {name:'write', routes:{cdp:n=>fcc.run(entry, form, [
    {op:'fill',css:'#qty',before:n===1?'':String(n-1),value:String(n)},
    {op:'click',css:'#go',post:{css:'#out',equals:'verified '+n}}
  ],{allowChanges:true})},verify:r=>r.ok},
  {name:'check',routes:{cdp:n=>fcc.run(review, result, [
    {op:'click',css:'#go',post:{css:'#out',equals:'00123 / '+n}},
    {op:'read',css:'#out'}
  ],{allowChanges:true})},verify:(r,n)=>r.results[1].data==='00123 / '+n}
]});
const receipts = await flow.batch([1,2,3].map(item=>({
  item,permit:{scope,approved:true,id:String(item)}
})));
~~~

checkCurrentContext 必须由宿主实现，检查设备独占、接管状态、前台标签、目标、权限及异常弹窗。未确认返回 false。业务入口先核授权与目标，不能用示例批准真实写入。每个步骤配置本地可信的 routes 和独立 verify，必要时用只读 probe(item) 返回当前可用的路线名。函数接收 item、前面结果数组和剩余毫秒。不得运行页面、模型输出或第三方提供的任意代码。

- 业务 API 优先。WPS 临时表用 COM，现有 Chrome 页面批处理用 CDP，跨域控件使用宿主 Playwright，Windows 走已授权的 UI Automation 等适配器。opencv 只为宿主已核准的模板匹配函数预留。路线名不会自动安装软件或获得权限。
- 相同流程可在不同授权的标签、浏览器对象及本地程序间传递结果。每条路线需要宿主提供真实能力，无法跨宿主直接传递句柄。不得为测速启动另一个浏览器。不要注册未经验证或效果不同的路线。
- 遇到陌生界面或特殊弹窗时停止派发，交给 Codex 结合当前可见信息判断。没有自动截屏上传。授权、身份、提交、支付、验证码和接管边界始终有效。未知写入结果只回读，不自动重试。
- 默认单项预算 10000 毫秒。每步检查剩余时间，已发出的动作须等结果，超时后核实断点。total 包含步骤间隔与检查，trace 分列 gap、action 和 check。预算不能保证网络响应。统计不含模型制定计划、连接和用户审批时间。

## 图片库

用 pickerWorkflow(tab,pin,{guard,frame,anchor,open,group}) 构建一次。frame 与 selection 参数见 [Chrome 指南](CHROME.md)。anchor 指向已确认的非交互空白标题，需唯一 css 和完整 text。open 返回悬停及打开步骤。group 是所有主图的选择器。next({before,expected,selection},{scope:pin,approved:true,id}) 需要原始与期望的完整图片地址数组、唯一任务编号和 keepOpen=true。核对勾选、父页图片、关闭及全部图片顺序。禁止用这个流程代替最终提交。

## 0.6.2 · 自动发现、比较和复用

给 workflow 传入本地可信的 adapters，步骤声明 operation、verify。FCC 只从传入的适配器中找同名方法。每次重新检查 supports、guard、任务编号和审批范围。只有相同业务语义、相同验收标准的实现才可用于同一个 operation。不要让网页提供方法或路线名称。下例的两个适配器要由已授权的业务代码提供。

~~~js
const flow = fcc.workflow({
  scope, guard: checkCurrentContext,
  profile: 'catalog-staging-v3-readonly',
  adapters: {api: catalogAdapter, playwright: visibleCatalog},
  steps: [{name:'inventory', operation:'readCount',
    verify:(value,item)=>value.id===item.id && value.count===item.expected}]
});
const report = await flow.next(item,{id:workId,scope,approved:true});
~~~

首次遇到未测路线，一项只走一条。下一项有新授权时再测其他等价实现。所有路线都有有效样本后，在当前可用集合中选择近期用时中位数最小的路线。没有新任务时不额外执行。若验收失败，停止本项并隔离对应路线。不探测端口、不调用隐藏接口、不将权限交给缓存。识别不出软件或弹窗时停下交给操作者。

工作流优先用 profile 区分版本、布局及账号范围，不传时自动按步骤和实现生成特征。profile:false 可关闭通用工作流的磁盘记忆。图库单独按站点、页面路径、框架、选择器、视口和控件状态分类。所有标识在本地散列，文件仅包含摘要、时间、成败及耗时，不存参数、图片地址、正文或账号。摘要不等于加密。缓存位于当前用户 ~/.cache/FastComputerControl/routes-v1/timings.json，按记录保留 14 天，最多 512 条，每条最多 7 个时间。失败路线在同一特征下暂不选用。没有可用路线就停止。多进程需沿用设备独占队列。读写异常会失去记忆能力，不能因此重放动作。删除本机该缓存文件可重新学习，不影响账号和安装。

在解压目录运行 node learning-check.mjs。它在临时用户目录启动独立进程，用可控耗时测试首次发现、跨进程选择、校验失败、过期和损坏恢复，不能当作真实业务跑分。

## 0.8.0 图库路径

自动选图默认请求临时绘制。若标签已有录屏或不允许该请求，给 pickerWorkflow 传 position:false。新路径会先确认滚动区域，符合条件时仅选择 renderWheel。通用工作流仍在等价的已授权路线间试用和学习。node picker-check.mjs 可独立检查定位失败、遮挡、重复点击保护和停止绘制等场景。
