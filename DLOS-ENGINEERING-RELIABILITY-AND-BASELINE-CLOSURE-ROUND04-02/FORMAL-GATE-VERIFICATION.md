# 正式门禁复验报告（WP-03）

**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`
**门禁脚本：** `.uishot/gate_on_verify.py`（源工作区未跟踪；SHA `6330fcec66ab02c7c0b598de1d6fbfd017d5a5e1e08e8c592d5df5f08434f56a`，逐字节复制到独立副本后执行，未修改）
**原始证据：** `evidence/wp03/formal-gate-run1.log`（2,834 B）、`run-meta.txt`、`evidence/scripts/gate_on_verify.py`

---

## 1. 配置与口径登记

| 项 | 实测 |
| --- | --- |
| 测试环境 | 独立副本 `test-copy`，Python 3.13.14，`E:\0\pydeps`，真实模型 `llamacpp-server` ready=True（加载 38.9s） |
| 现有正式门禁要求 | `P0-3-正式门禁口径.md`、`V4-正式门禁验证.md`：`require_auth=true`，未解锁 HTTP/WS 一律 401；建档、真实链路、确认拒绝、锁定失效、错密码拒绝、重解锁 |
| 实际执行配置 | 脚本在隔离临时目录 `C:\Users\SHAONV~1\AppData\Local\Temp\jarvis-gateon-atufz0fl\config.toml` 中仅把 `[security] require_auth` 改为 `true`，其余配置与仓库一致；数据目录隔离到该临时目录 |
| 仓库开发配置 | `config.toml:85` `require_auth = false`（**如实记录，未改动**）；脚本启动输出确认 `仓库 config.toml 的 require_auth = False（开发期配置，未改动）` |
| 门禁判定规则 | 14 项全部 `[ok]` → PASS；未修改任何断言或标准 |

## 2. 逐项结果（14/14 PASS）

| # | 门禁项 | 结果 | 证据要点 |
| --- | --- | --- | --- |
| 01 | 启动后公开 auth 状态 | PASS | `require_auth=True unlocked=False initialized=False` |
| 02 | 未带会话 `/api/state` → 401 | PASS | HTTP 401 `need_unlock=True` |
| 03 | 伪造会话令牌 → 401 | PASS | HTTP 401 |
| 04 | 未解锁 `POST /api/command` → 401 且不执行 | PASS | HTTP 401 |
| 05 | 未解锁 WebSocket `/ws` 升级 → 401 | PASS | HTTP 401 |
| 06 | 首次建档 `/api/auth/setup` | PASS | `factors=['password'] ttl=1800s` |
| 07 | 带会话 `/api/state` → 200 | PASS | `version=0.35.8 actions=19 unlocked=True` |
| 08 | 带会话 WS 升级 → 101 | PASS | HTTP 101 |
| 09 | 解锁后真实链路（列桌面、report verified） | PASS | `134 项，18ms` |
| 10 | 解锁后记忆写入 `/api/facts` 可见 | PASS | 已写入 |
| 11 | 确认路径拒绝并审计 | PASS | 审计 3 条，状态 `['denied','verified']` |
| 12 | 锁定 `/api/auth/lock` → 旧会话 401 | PASS | HTTP 401 |
| 13 | 错误密码解锁被拒 | PASS | `reason_code=bad_password` |
| 14 | 正确密码重新解锁 | PASS | 新会话可访问 `/api/state` |

进程输出另有一条 `[WS] 127.0.0.1:59594 断开：ConnectionAbortedError: [WinError 10053]`，属用例结束后正常连接中止，未导致任何门禁项失败。

## 3. 门禁脚本身份标注缺陷（重要）

`gate_on_verify.py:34,48` 固定 `FINAL_TAG = "v0.35.8"` 并把 `git rev-parse v0.35.8^{commit}` 打印为「代码 commit：6be35dc…」。本次日志头部因此显示 **tag 提交而非实际 HEAD**，同时正确显示「工作树与 v0.35.8 的代码差异（jarvis/tests/config.toml）：存在差异！」。

- **实际执行身份以本报告的 HEAD `e0171d8` 与独立副本身份为准**，不得按日志头误读为 `6be35dc`。
- 该脚本身份标注缺陷登记为 **D-03**，修复需 Owner 单独授权（本任务不得修改测试标准或脚本后重跑掩盖）。

## 4. 结论与边界

当前 HEAD 在隔离 `require_auth=true` 配置下 **正式门禁 14/14 PASS**，历史 V4 14/14 不再被直接引用为当前证据。但仓库交付态配置仍为 `require_auth=false`，**不能视为已满足正式交付认证要求**（见 WP-08 与 D-08）；且门禁 PASS 不代表 S1.5.1 封板或安全执行链路已获授权。
