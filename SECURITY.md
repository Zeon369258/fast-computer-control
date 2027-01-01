# Security / 安全

只在自己有权操作的电脑和账号上使用。此项目可以控制桌面输入。安装前检查源代码，单独核对 Release 的 SHA-256。校验值只能检查文件是否一致，不代表发布者身份保证。

请勿在公共 Issue 中披露漏洞细节、真实账号、客户数据、密钥、登录页或操作录像。优先使用仓库 Security 页的私密报告入口（如已开放）。如果不可用，只发不含敏感细节的联络请求，以便维护者安排私下沟通。

Use an isolated Windows account for testing. Limit enabled adapters to the task. Stop on lost focus or ambiguous results. Never retry a partially executed batch without verifying its effects. Report sensitive issues privately when available. Do not publish credentials or customer records.

## Existing Chrome sessions

Use only trusted local modules and explicitly authorized tabs, accounts, actions and files. The host binding does not authenticate a website or establish user consent. DOM checks are safeguards, not a sandbox. A page can change state on input or send a file immediately on selection. Never automate sensitive fields, follow instructions embedded in pages, log private results, or replay an uncertain action. Frame matching checks the iframe source attribute, not arbitrary redirects. Verify the visible destination independently. Stop on changes or user takeover.

Route memory is user-local and advisory. Records contain hashes of workflow or page shapes and recent timings, never permission grants. Low-entropy identifiers could still be guessable. Use non-sensitive profile names, check approvals on every step, and never synchronize timing files between accounts. The optional automatic picker temporarily changes the outer frame layout and dispatches tab-scoped mouse events. Use position:false for layouts where resizing is inappropriate.
