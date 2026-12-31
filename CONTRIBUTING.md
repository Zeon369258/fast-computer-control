# Contributing / 参与贡献

优先提交可以独立复测的小改动。先说明场景、预期、失败步骤和安全边界。不要在 Issue 或 PR 中附上公司数据、客户信息、令牌、桌面截图或真实路径。

1. 用样本数据复现，记录系统、应用版本、缩放比例和输入法。改进速度时保留原来的结果校验，分开记录首次、后续和失败轮次。
2. 在独立环境运行 fast-computer-control/scripts/verify.py。变更技能目录后，使用 Python 3.11 在仓库根目录重算清单。不要在真实账户上跑自动化回归。

~~~powershell
python -B -c "import install; install.ROOT.joinpath('skill.sha256').write_text(install.digest(install.SRC)+chr(10),encoding='ascii')"
~~~

3. PR 写明改动、测试结果、未测范围。不要提交虚拟环境、应用数据、凭据和设备编号。遵守 LICENSE 和 NOTICE，保留既有署名。

Please include a minimal reproduction with synthetic data, expected behavior and verification steps. Keep safety checks intact. Contributions must be compatible with GPL-3.0-only and the attribution notice.
