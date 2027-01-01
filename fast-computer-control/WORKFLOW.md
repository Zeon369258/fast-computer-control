# 从一次操作到重复任务

同一任务在同一授权范围内使用一个 workflow 对象。按动作、目标应用、页面布局、账号与结果校验方式分组，输入值作为参数。范围变了重新绑定。首次执行记录分段耗时，第二项开始前暂停派发，检查环境、可用路线和上次结果。每个新项目最多执行一条写入路径。多个等价且已批准的实现各取得样本后，按最近五个成功样本的中位数逐步选路。异常变慢会进入重新评估。没有为速度重放已执行写入。统计只保留在本次对象内。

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
