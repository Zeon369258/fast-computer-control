# Fast Computer Control

A Windows Skill and a local stdio MCP server for Codex. Group predictable steps into a single call and verify what the target application actually received. [中文文档](README.md) · [Release history and benchmarks (中文)](CHANGELOG.md)

A remote test once showed a successful click and an empty input box. The fix was to send scan codes and verify the resulting cells in a separate WPS workbook. That distinction matters for benchmarks too. Reading HTML and clicking a link answer different questions.

## Changes in 0.5.1

Adjacent checks for different apps share one live window enumeration. Repeated WPS writes of the same dimensions reuse the range and verify every value. Public title and H1 reads support gzip with a size limit before and after decompression. Browser link checks, browser clicks and ToDesk status queries keep their previous behavior. Upgrades from an unmodified 0.5.0 preserve per-machine settings.

## Try it

Download the [Windows ZIP](https://github.com/Zeon369258/fast-computer-control/releases/latest), extract it, review the code, LICENSE and NOTICE, then run the following commands in PowerShell. Use 64-bit Windows and Python 3.11–3.13 with venv, pip and access to a trusted package index.

~~~powershell
.\Install.ps1 -Plan
.\Install.ps1
.\Install.ps1 -Check
~~~

The installer creates an isolated environment in CODEX_HOME/runtimes/fcc051, adds a Skill and merges its MCP and instruction entries. It backs up the original files under CODEX_HOME/backups. It does not import accounts. Open a new session and call auto with this input.

~~~json
{"jobs":[{"kind":"status"}]}
~~~

Expect version 0.5.1. The global rule asks Codex to try auto before built-in UI controls for supported tasks. This is a preference, not an interceptor. Inspect the actual business call and its trace. A status check alone does not count. Optional FCC_LOG_DIR stores local timing records. FCC_SITES maps approved HTTPS origins to paths and title checks for static HTML. Only a connection failure on a read can trigger a second route. Never replay uncertain actions. See the [examples](fast-computer-control/SKILL.md) for bound EDIT operations and limits.

WPS ET can check sample rows in a new scratch workbook. Win32 EDIT operations require an explicit process and title binding. Chrome can verify local test forms or compare an approved public page with an HTTPS read. Weixin search, visible ERP inventory and ToDesk checks are opt-in. See the [configuration examples](README.md#可选配置与安全) and [Skill](fast-computer-control/SKILL.md).

Hold Escape to stop at the next checkpoint. Completed actions cannot be undone automatically. Never run foreground tests while someone is using the same desktop. Review [SECURITY.md](SECURITY.md) before testing.

## Attribution

GPL-3.0-only with the attribution preservation term in [NOTICE](NOTICE) under section 7(b). Retain the specified attribution when distributing covered code or modified versions. Please credit public demonstrations and tutorials as follows.

> Fast Computer Control · Zeon369258 · https://github.com/Zeon369258/fast-computer-control

Independent output that does not contain covered material is not automatically subject to the GPL. This is an independent project.
