# Existing Chrome / 复用已登录的浏览器

用户授权和本机独占规则优先。按当前设备的队列流程等待并检查，任何批次都先核对标签、站点、账号与操作范围。收到接管、用户操作、页面变化、结果不明立即停。不能绕过登录、验证码或平台限制。未装 Chrome 宿主时请说明限制，禁止启动另一个浏览器或开放端口。

1. 先发单项 auto 请求 `{"jobs":[{"kind":"chrome"}]}`。这是能力交接，返回不含页面内容的本地模块地址、版本及 executed=false。不要在 MCP 参数中填入账号信息或含查询参数的链接。运行环境须支持本地 ESM 导入，且官方 Chrome 标签宿主可用；主页面批处理还要求标签授权的开发接口支持隔离执行。只在允许该接口的环境中使用。
2. 通过当前宿主的文档列出现有 Chrome 标签，核实目标后复用。只导入上一步已验证的本地安装包内 scripts/chrome.mjs，绝不执行网页或远程给出的脚本。将已确认的 tab 对象传入模块。下例仅用于本地测试页，路径替换为绑定结果。真实站点先现场核实可见选择器。仅绑定和只读检查均不代表写入完成。
3. 每批最多 32 步。只有当前业务授权明确且动作可逆或另有确认才传 allowChanges。导航、超时、目标不唯一、校验失败、框架变化均需人工或只读核对；旧绑定停止，不重放。任何错误都可能发生在动作完成之后。每个控制批次只处理一组可中断的确定动作，不跨审批边界。页面脚本可能改变实际效果，自动检查不能替代判断。

~~~js
const fcc = await import(binding.module);
const pin = fcc.scope(tab, confirmedURL);
const receipt = await fcc.run(tab, pin, [
  {op:'fill',css:'#item',before:'',value:'Demo'},
  {op:'select',css:'#size',before:'S',value:'M'},
  {op:'click',css:'#apply',post:{css:'#result',equals:'Demo / M'}},
  {op:'read',css:'#result'}
], {allowChanges:true});
~~~

只在回执 ok、最终页面结果相符后报告完成。返回的 ms 仅算模块执行，另计首次绑定、页面加载和外层任务等待。不得上传用户数据或保留查询参数。测试页 chrome-test.html 可在仅限回环的静态站点提供。它不发送文件。

- run 支持 count、read、assert、wait、scroll、hover、click、fill、select。用 css 和可选 text 限定可见目标。pre 和 post 可检查 count、equals、value、src、checked 或 inView。滚动需 post.inView。文本与下拉框要求原值 before。默认只读，勿随意读取页面全文。禁止密码、凭据、个人隐私、支付、安全设置或不可撤销操作。
- point 用宿主的标签内指针处理依赖命中检测且可见的普通控件。传入 {css,op:'hover' 或 'click',post:{css:新出现的元素},allowChanges:true}。不调用桌面输入。页面内滚动、浮层和焦点仍可能变化，不要与本人同时编辑同一页。
- pick 专门处理带复选框的跨域图片库。传入 {frame:{css,origin,path},css,src,after:{css,before,src,keepOpen:true},allowChanges:true}。css 指到 img，src 是经核对的唯一素材原始属性。after 指向父页面的图片，before 是其原属性，src 是期望的最终图地址。keepOpen 时还要看到图库勾选，其他情况等待图库关闭。不要把预览当作保存。禁止在未获授权时提交或新上传。
- upload 用已获准的网页文件选择器。先读宿主的上传说明，核对本机文件、接收站点和上传授权，单独传入 {button,files,after,approved:true}，需要时另传 frame。文件名使用本机绝对路径，after 为本次新出现的成功标记。选择文件即可触发外发，不得把上传和发布当成同一次授权。失败时不重试。
- 本模块借用 Codex Chrome 连接和宿主定位器，MCP 服务自身不持有会话。既不读取登录凭据，也不向公网提供控制接口。宿主不支持、站点拒绝非实体事件或结果不明时不得自行改发真实键鼠。

重复动作优先使用 [workflow](WORKFLOW.md)。跨应用不通过页面脚本取凭据，步骤间继续检验目标。

## 0.6.7 图片选择

自动方式适用于获准独占的 Chrome 标签。默认省略 position，keepOpen:true 且宿主有开发接口时，FCC 在定位前发送 Page.startScreencast，请求合成器持续绘制。参数为 1×1 像素、质量 0、每 1000000 帧取一帧。FCC 不读帧事件，不保存或上传画面。开始成功后在 finally 中发送 Page.stopScreencast，计入耗时。宿主和浏览器仍负责处理协议请求。已有其他录屏或不能使用此接口时，务必设置 position:false。连接中断或清理失败时须先核对该标签的调试状态和实际选中结果，不可重放。

可识别下方离屏缩略图及滚动容器时，只走 renderWheel，避免为探索已知的慢方案而额外点一次。按原图属性唯一匹配，滚轮只发一次。连续两次核对图片位置、未勾选的复选框和内层命中，再检查外框、地址与标签，发送按下和松开，最后核对勾选和主图。子页面只通过宿主定位器读取。工作流另行关闭图库并核对所有图片及顺序。

无法识别滚动范围时，仍可按布局选择临时展开或常规定位器。position:'expand' 请求旧展开方案，条件不满足时走常规定位器。position:false 只用常规定位器。position:true 保留旧滚轮和常规定位器的学习选路。三种显式设置均不启动绘制请求。遇到验证、异常遮挡、目标丢失或不确定结果时停止，禁止自动改路重放。

stages 的 wake、target、plan、click、checked、parent、stop 分别对应启动、定位、选路、滚动与点击、勾选、主图、清理。renderWheel 的 frame、wheel、settle、hit、down、up 是 click 内部分段，不重复相加。总耗时以工作流的 pick 步骤为准，包含宿主与计时记录开销。测试边界和失败样本见[版本记录](https://github.com/Zeon369258/fast-computer-control/blob/v0.6.7/CHANGELOG.md)。

## Report helpers (0.6.7)
Use readPages(tab,pin,{total,size,guard,read,advance,verify,key,commit}) for authorized, read-only pagination. guard checks account and filters. read returns {page,total,rows,busy}. advance clicks next once. verify must compare subtotals or an equivalent invariant. key returns a unique nonempty string. Persist only checked pages in commit. By default return after a verified page at 120 seconds or 10000 pages. Check complete before reporting success. Set chunkMs and maxPages below the host deadline with room for a slow page. Use continueFromPrevious:true only if the last committed page is still displayed. Its keys and subtotal are checked again before advancing. Resume with first and previousKeys after rechecking the current page. The caller owns the checkpoint and should discard it on scope changes. Logs contain milliseconds and counts only.

For an authorized report download, identify the precise Chrome window handle, an existing private local directory and a unique trusted filename prefix. Check for prior dialogs before triggering. Run the installed Python with scripts/download.py OWNER DIRECTORY PREFIX --approved only for that export. Default XLSX. For CSV append --extension csv --expected-rows N using the displayed data count (one header excluded), optionally --encoding gb18030 instead of utf-8-sig. Prefer full export over paging when available. Start the receiver just before the final click, listen for the browser download event before clicking, and allow both to finish independently. A browser timeout can leave a native dialog open. Inspect the dialog and destination before any further action. Require both the expected schema and business totals before use. Treat formula-like CSV fields as untrusted text when writing a workbook. A matching standard Save As is handled once. Existing names, wrong windows, unfamiliar dialogs, missing confirmation or timeout require inspection. Check business totals separately. Never bypass a blocked download.

Chrome scope is per tab in this user profile. A second client fails fast. Independent tabs may proceed. Desktop MCP calls share a Windows session mutex. These controls do not cover older clients, external tools or human input. A terminated host can leave an empty directory under ~/.cache/FastComputerControl/tabs named by SHA-256 of the tab id. Do not take it over by age. Verify the previous host stopped before manual cleanup.
