# 主入口与启动单实例验证报告（WP-04）

**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`
**原始证据：** `evidence/wp04/startup-test.json`（run1）、`run2-startup-test.json`（run2，最终有效）、4 组 `app*.log` 快照、`evidence/scripts/wp04_startup_test.py`

---

## 1. 入口静态核查

| 入口 | 实测内容与结论 |
| --- | --- |
| `Jarvis.bat` | `chcp 65001` → `cd /d "%~dp0"` → `python app.py %*`，失败 `pause`；进入单进程兜底路径 |
| `app.py` | 重导出 `jarvis.entry.open_window, run`；默认 `--port 0`（自动分配），文档注明分离模式正式入口为 `core_main.py` + `supervisor.py` |
| `launch.pyw` | `PORT=8765`；`_running(port)` L48-54 以 `"<title>Jarvis</title>" in r.read(4096)` 判定实例；`JARVIS_HEADLESS=1` 时不弹浏览器 |
| 桌面快捷方式 | `C:\Users\SHAONVDEMENG\Desktop\Jarvis.lnk` 存在，2,453 B，mtime 2026-12-05 12:35:25；目标 **NOT_VERIFIABLE**（COM/`WScript.Shell` 读取被安全策略阻止，未绕过） |
| `/api/shutdown` | `jarvis/server/app.py:1337` 为 **POST** 路由（先回 `{"ok": true}` 再 `_shutdown_soon()`）；run1 用 GET 得 404 为测试脚本方法错误，run2 已修正并复验（D-10 `VERIFIED_CLOSED`） |

## 2. 真实行为测试结果（run2，最终有效）

| 验证项 | 结果 | 证据 |
| --- | --- | --- |
| 启动前 8765 空闲 | PASS | `port_8765_free_before = true` |
| 首次真实启动 `launch.pyw`（`JARVIS_HEADLESS=1`） | PASS | 3.72 s 服务就绪，HTTP 200（run1 10.21 s） |
| `/`、`/index.html`、`/life`、`/life.html`、`/presence`、`/presence.html` | PASS | 6 个路径全部 HTTP 200，响应体与 HEAD `jarvis/ui/index.html` **逐字节一致**，标题 `回声 · Digital Life OS`；未启动历史页面或独立 Demo |
| 已有实例检测 `_running(8765)`（对真实运行中服务） | **FAIL（确认失效）** | 返回 `False`，`CONFIRMED_FALSE_NEGATIVE`；run1/run2 两次一致 |
| 重复启动是否产生第二个进程尝试 | **FAIL（确认误判）** | 第二次 `launch.pyw` 退出码 **3**，日志出现 `[错误] 无法监听端口 8765：[WinError 10048] … 是不是已经有一个 Jarvis 在运行？`；首个服务仍存活 |
| 已有实例能否正确激活窗口 | **NOT_VERIFIABLE（HEADLESS 模式）** | 因 `_running` 恒 `False`，实际从未进入「唤起窗口」分支；未开启 GUI 避免干扰用户桌面 |
| 正常关闭 | PASS | `POST /api/shutdown` → 200 `{"ok": true}`，launch 进程退出码 **0**，8765 释放 |
| 异常/关闭后重新启动 | PASS | 7.42 s 再次就绪，随后 `POST /api/shutdown` → 200，端口释放 |
| 启动失败可追溯日志 | PASS | `test-copy/logs/app.log`（快照见 `evidence/wp04/run2-app-final.log`）记录完整启动与端口冲突错误 |

## 3. 确认的缺陷与根因

**D-01（CONFIRMED）：** `launch.pyw:52` 检测固定字符串 `"<title>Jarvis</title>"`，而当前真实主舞台 `jarvis/ui/index.html:6` 为 `<title>回声 · Digital Life OS</title>`。对运行中的服务，`_running(8765)` 实测恒 `False`，导致重复启动不唤起已有窗口，而是进入启动分支并在 8765 上触发 `WinError 10048`；若非 headless，还会弹出「启动失败」消息框并留下 `logs/app.log` 错误。最小变更方案见 `FIX-PROPOSALS-AND-AUTHORIZATION-REQUESTS.md`，**本任务未修改启动器**。

## 4. 测试环境披露

run2 重复启动测试通过测试侧 shim 将 `ctypes.windll.user32.MessageBoxW` 置为 no-op，仅防止模态弹窗阻塞自动化；未修改 `launch.pyw` 任何业务逻辑或代码文件，且已明确记录在 `run2-startup-test.json` 的 `modal_dialog_shimmed` 字段。独立副本共享 `E:/Jarvis/data` 的问题见 `README.md` §5。
