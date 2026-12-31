# 缺陷与证据统一登记表（WP-09）

**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`
**状态枚举（仅限）：** `OPEN` / `CONFIRMED` / `FIX_PROPOSED` / `FIX_AUTHORIZATION_REQUIRED` / `FIXED_PENDING_VERIFICATION` / `VERIFIED_CLOSED` / `BLOCKED` / `NOT_VERIFIABLE` / `NOT_EXECUTED`
**纪律：** 不把 `FIX_PROPOSED` 写成 `FIXED`，不把 `FIXED_PENDING_VERIFICATION` 写成 `VERIFIED_CLOSED`；未修改任何生产代码或历史数据。

---

## 汇总表

| ID | 问题描述 | 严重性 | 根因状态 | 当前状态 | 所需授权 |
| --- | --- | --- | --- | --- | --- |
| D-01 | `launch.pyw` 单实例标题检测失效，重复启动触发端口冲突 | 中 | 明确 | `CONFIRMED` | AUTH-01（启动器修复） |
| D-02 | `E:\0\pydeps` cp313 ABI 与 Python 3.12 不匹配 | 中 | 明确 | `CONFIRMED` | 无需代码授权（环境选择） |
| D-03 | 门禁脚本头部把 tag commit 标为「代码 commit」 | 中 | 明确 | `CONFIRMED` | AUTH-02（测试脚本修订） |
| D-04 | 3×8h 长稳三个周期未执行 | 高 | 排期/干扰条件 | `NOT_EXECUTED` | AUTH-03（受控长稳窗口） |
| D-05 | 短时观察渲染进程 PID 归因不稳定、部分指标未采集 | 中 | 采样器局限 | `NOT_VERIFIABLE` | AUTH-03（采样器增强） |
| D-06 | `purge()` 缺少调用者身份与主用户的运行时绑定 | 高 | 明确 | `CONFIRMED` | AUTH-04（L4 授权模型） |
| D-07 | ComfyUI 六项安全问题仍存在 | 高 | 明确 | `CONFIRMED` | AUTH-05（六项修复） |
| D-08 | 仓库 `config.toml:85` `require_auth=false` | 高 | 明确（开发态设计） | `CONFIRMED` | AUTH-06（正式切换） |
| D-09 | 桌面 `Jarvis.lnk` 目标无法安全读取 | 低 | 工具限制 | `NOT_VERIFIABLE` | 无需代码授权 |
| D-10 | WP-04 run1 误用 GET `/api/shutdown` 得 404 | 低 | 测试脚本方法错误 | `VERIFIED_CLOSED` | 无需授权（run2 已修正复验） |
| D-11 | 历史 Renderer Private +1.94 MB/h 不能对应当前 HEAD | 高 | 证据身份不对应 | `NOT_VERIFIABLE` | 同 AUTH-03 |
| D-12 | `config.toml:7` 写死绝对路径 `root="E:/Jarvis"` 致测试副本共享数据目录 | 中 | 明确 | `CONFIRMED` | AUTH-07（测试隔离配置） |
| D-13 | `E:\Jarvis\data\audit.jsonl` 完整性校验第 104 行断点 | 高 | 未查明 | `CONFIRMED`（根因 `NOT_VERIFIABLE`） | AUTH-08（审计链调查） |

---

## 逐项登记

### D-01 · `launch.pyw` 单实例检测失效
- **问题描述**：`_running(8765)` 查找 `<title>Jarvis</title>`，实际主舞台标题为 `回声 · Digital Life OS`；对运行中服务返回 `False`，重复启动尝试再次绑定 8765。
- **证据位置**：`evidence/wp04/run2-startup-test.json`、`run2-app-after-duplicate.log`（`[错误] 无法监听端口 8765：[WinError 10048]`）、`startup-test.json`；`launch.pyw:48-54,63`、`jarvis/ui/index.html:6`。
- **对应代码身份**：`e0171d8`（独立副本与源工作区 Git 规范化一致）。
- **严重性 / 影响范围**：中；桌面重复点击触发双实例启动失败与弹窗，日志留错。
- **根因状态 / 当前状态**：明确 / `CONFIRMED`（实际行为复现两次）。
- **解决建议 / 所需授权**：见 `FIX-PROPOSALS-AND-AUTHORIZATION-REQUESTS.md` FP-01 / AUTH-01。
- **回归方法**：启动后重复运行 `launch.pyw`，断言 `_running=True`、第二次仅唤起窗口、进程数不增、无端口冲突；负向测未启动/异标题/8765 被他程序占用。
- **关闭条件**：Owner 批准修复、实施并通过上述正/负向回归后方可转 `VERIFIED_CLOSED`。

### D-02 · 依赖 ABI 与解释器不匹配
- **问题描述**：`E:\0\pydeps` 中 numpy/cv2 为 cp313 编译，Python 3.12 运行 `ensure_deps()` 后导入失败，导致 27/29 测试文件导入错误。
- **证据位置**：`evidence/wp02/full-regression-run1.log`、`run2.log`、`interpreter-verification.txt`、`full-regression-run3.log`；`jarvis/security/deps.py:26-68`。
- **严重性 / 影响范围**：中；测试环境选择错误会制造大面积假失败。
- **根因状态 / 当前状态**：明确 / `CONFIRMED`（使用 Python 3.13.14 后 29/29 PASS）。
- **解决建议**：固定使用 cpython-313 解释器或为 3.12 提供兼容依赖目录；不改代码。
- **所需授权**：无生产代码授权；纳入测试环境规范。
- **回归方法**：记录解释器 `sys.implementation.cache_tag` 并做 `import numpy, cv2` 冒烟。
- **关闭条件**：测试环境文档锁定解释器与依赖 ABI 即可关闭（本包已给出，保留 `CONFIRMED` 供复验方确认）。

### D-03 · 门禁脚本身份标注误导
- **问题描述**：`gate_on_verify.py:34,48` 固定打印 `v0.35.8` 对应 commit `6be35dc` 为「代码 commit」，与实际执行 HEAD `e0171d8` 不符。
- **证据位置**：`evidence/wp03/formal-gate-run1.log` 第 5–7 行、`evidence/scripts/gate_on_verify.py`。
- **严重性 / 影响范围**：中；易导致跨版本证据混用。
- **根因状态 / 当前状态**：明确 / `CONFIRMED`。
- **解决建议 / 授权**：FP-02 / AUTH-02。
- **回归方法**：门禁日志头 `git rev-parse HEAD` 与实际被测副本 HEAD 一致，且标明 tag 与 HEAD 差异。
- **关闭条件**：脚本修订获授权、复跑门禁 14/14 且身份头准确。

### D-04 · 3×8h 长稳周期未执行
- **问题描述**：三个独立 8h 周期均未执行。
- **证据位置**：`STABILITY-AND-RESOURCE-OBSERVATION-REPORT.md` §1、`evidence/wp05/short-soak-meta.txt`。
- **严重性 / 影响范围**：高；当前 HEAD 无完整长稳证据，不支持封板或性能声明。
- **根因状态 / 当前状态**：条件不满足（21:23 早于建议 23:00 起点；其他活动程序干扰；≥24h 排期不可用）/ `NOT_EXECUTED`。
- **解决建议 / 授权**：AUTH-03（23:00 后受控窗口、独立数据目录、三周期分别报告）。
- **回归方法**：三周期原始 jsonl 与 proc/page 采样完整、阈值按既定口径判定。
- **关闭条件**：三周期真实执行并按周期分别出具结论。

### D-05 · 短时观察采样器局限
- **问题描述**：主 renderer 按最大 WS 选取在进程数变化时不稳定；ArrayBuffer/SharedArrayBuffer 与 GPU Buffer/纹理字节数未采集；无 blank 对照。
- **证据位置**：`evidence/wp05/short-soak-analysis.json` 的 `proc_samples` 与 `metrics_not_collected_in_short_run`。
- **严重性 / 影响范围**：中；6 分钟数据不可用于泄漏斜率结论。
- **根因状态 / 当前状态**：采样器设计与时长限制 / `NOT_VERIFIABLE`。
- **解决建议 / 授权**：AUTH-03 中同步增强采样器（按稳定 PID 归因、补充指标与对照周期）。
- **回归方法**：短时对照验证 PID 归因稳定与指标完整。
- **关闭条件**：增强后采样器通过对照验证并用于正式长稳。

### D-06 · `purge()` 调用者授权绑定未闭环
- **问题描述**：`purge_credentials` 仅验证 L4 令牌与墓碑一致性，未绑定运行时调用者身份；全表清空 `sovereign_credentials`。
- **证据位置**：`PURGE-AUTHORIZATION-BOUNDARY-AUDIT.md`、`jarvis/core/sovereign.py:558-630,845-895,898-925`、`evidence/wp06/l4-probe.log`（16/16 仅覆盖令牌侧）。
- **严重性 / 影响范围**：高（L4 执行链路前置阻断）；当前开关关、生产 0 调用，无即时利用面。
- **根因状态 / 当前状态**：明确 / `CONFIRMED`。
- **解决建议 / 授权**：FP-04 / AUTH-04。
- **回归方法**：有效令牌但非主用户会话必须拒绝；主用户会话 + 有效 L4 允许清空并先记墓碑；审计链不断裂。
- **关闭条件**：Owner 裁定授权模型、修复实施并通过正负向回归。

### D-07 · ComfyUI 六项安全问题
- **问题描述**：C-01～C-06 全部仍存在（`comfyui_enabled=false`，接口未实现）。
- **证据位置**：`COMFYUI-SECURITY-STATUS-REASSESSMENT.md`、`jarvis/core/comfy.py:78-100,169,180-217,337-352`。
- **严重性 / 影响范围**：高（激活前置阻断）；当前关闭无执行面。
- **根因状态 / 当前状态**：明确 / `CONFIRMED`。
- **解决建议 / 授权**：FP-05 / AUTH-05。
- **回归方法**：每项正负向单测 + 隔离探针，保持关闭态 37/37 回归。
- **关闭条件**：六项逐项修完并通过验证，Owner 授权真实执行。

### D-08 · 正式交付认证配置未切换
- **问题描述**：仓库 `config.toml:85` 仍为 `require_auth=false`。
- **证据位置**：`PRODUCTION-CONFIGURATION-AND-SECURITY-BASELINE.md`、`evidence/wp03/formal-gate-run1.log`、`config.toml:82-86`。
- **严重性 / 影响范围**：高（交付态误用即无鉴权暴露）；隔离 `true` 下 14/14 已通过。
- **根因状态 / 当前状态**：明确（开发配置）/ `CONFIRMED`。
- **解决建议 / 授权**：FP-06 / AUTH-06。
- **回归方法**：正式隔离配置复验 14/14 + 橙色提示条消失。
- **关闭条件**：Owner 批准切换并在正式交付配置上复验通过。

### D-09 · 桌面快捷方式目标
- **问题描述**：`Jarvis.lnk` 目标无法安全读取。
- **证据位置**：`evidence/wp04/run2-startup-test.json` 的 `desktop_shortcut.target`。
- **严重性 / 影响范围**：低；无法验证快捷方式是否指向期望入口。
- **根因状态 / 当前状态**：COM/`WScript.Shell` 被安全策略拦截 / `NOT_VERIFIABLE`。
- **解决建议 / 所需授权**：由 Owner/用户以安全方式确认快捷方式目标；不绕过策略。
- **回归方法**：核对目标为 `launch.pyw` 或 `Jarvis.bat`。
- **关闭条件**：取得可审计的快捷方式目标证据。

### D-10 · WP-04 run1 关闭方法错误（已关闭）
- **问题描述**：run1 用 GET `/api/shutdown` 得 404，导致进程码 1、端口随后释放但语义不明。
- **证据位置**：`evidence/wp04/startup-test.json` 与 `run2-startup-test.json`；`jarvis/server/app.py:1337`。
- **严重性 / 影响范围**：低（测试脚本错误，非产品缺陷）。
- **根因状态 / 当前状态**：明确 / `VERIFIED_CLOSED`（run2 改 POST 后 200 `{"ok": true}`、进程码 0、端口释放）。
- **回归方法**：POST `/api/shutdown` 后断言 200 与端口释放。
- **关闭条件**：run2 已满足。

### D-11 · 历史 8h 数据身份不对应
- **问题描述**：历史 +1.94 MB/h 锚 `73079fe`/`v0.35.8`，当前 HEAD 含 11 个 UI 改动，无法直接沿用。
- **证据位置**：`STABILITY-AND-RESOURCE-OBSERVATION-REPORT.md` §1、`V1-版本关系表.md`。
- **严重性 / 影响范围**：高（性能口径风险）。
- **根因状态 / 当前状态**：证据身份不对应 / `NOT_VERIFIABLE`。
- **解决建议 / 所需授权**：AUTH-03 建立 HEAD 长稳基线。
- **关闭条件**：HEAD 3×8h 完成并出具独立结论。

### D-12 · 测试副本共享绝对数据根
- **问题描述**：`config.toml:7` `root = "E:/Jarvis"` 使独立代码副本启动服务时读写 `E:/Jarvis/data`，本轮追加 3 条「启动 / features」审计记录（mtime 21:37）。
- **证据位置**：`README.md` §5、`config.toml:6-13`、`E:\Jarvis\data\audit.jsonl` 尾部、`evidence/wp04/run2-app-final.log`。
- **严重性 / 影响范围**：中；测试与生产数据未完全隔离，影响长稳可信度。
- **根因状态 / 当前状态**：明确 / `CONFIRMED`。
- **解决建议 / 授权**：FP-07 / AUTH-07（测试用 `--data-dir` 或独立配置根）。
- **关闭条件**：独立副本运行前后 `E:/Jarvis/data` 零变更得到验证。

### D-13 · 共享审计文件完整性断点
- **问题描述**：`AuditLog.verify()` 对 `E:\Jarvis\data\audit.jsonl` 返回 `{'ok': False, 'checked': 75, 'legacy': 28, 'first_bad': 104, 'detail': '第 104 行的 prev 与上一条不衔接（中间有记录被删或换序）'}`。
- **证据位置**：`evidence/wp04/run2-app-after-duplicate.log`（启动警告）、只读复算 `jarvis/core/audit.py:172`；本轮仅追加尾部 3 条记录，破损位于第 104 行，非本轮造成。
- **严重性 / 影响范围**：高；审计完整性不可信，影响所有依赖审计链的结论。
- **根因状态 / 当前状态**：未查明（缺历史快照）/ `CONFIRMED`（当前完整性失败事实）；逐条历史归因 `NOT_VERIFIABLE`。
- **解决建议 / 授权**：FP-08 / AUTH-08（只读调查断点是人工删除、换序还是程序缺陷，禁止改写历史文件）。
- **回归方法**：修复/说明后 `AuditLog.verify().ok == True` 且给出可审计的断点解释；本任务不得自行修复。
- **关闭条件**：Owner 裁定处理方式并完成可追溯闭环。

---

## 证据索引（逐件 SHA 见 `MANIFEST.json`）

`evidence/wp01/`（1 文件）、`evidence/wp02/`（7 文件）、`evidence/wp03/`（2 文件）、`evidence/wp04/`（8 文件）、`evidence/wp05/`（5 文件）、`evidence/wp06/`（2 文件）、`evidence/scripts/`（7 文件），合计 **32 个原始证据/脚本文件**，全部纳入 ZIP 与 MANIFEST 逐件登记。
