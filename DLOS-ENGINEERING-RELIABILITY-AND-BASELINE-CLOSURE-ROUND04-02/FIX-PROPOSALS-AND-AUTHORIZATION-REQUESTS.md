# 最小修复方案与独立授权请求

**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`
**性质：** 全部为 `FIX_PROPOSED` / `FIX_AUTHORIZATION_REQUIRED`；**本任务未实施任何一项**，等待 GPT 独立复审与 Owner 书面批准。

---

## FP-01 / AUTH-01 · 启动器单实例检测（对应 D-01）

- **问题根因**：`launch.pyw:52` 硬编码 `<title>Jarvis</title>`，与 `jarvis/ui/index.html:6` 实际标题 `回声 · Digital Life OS` 不一致。
- **修改文件**：`launch.pyw`（仅入口层）；如同步统一标题规范，再评估 `jarvis/ui/index.html:6` 与相关测试断言。
- **修改范围（最小）**：把 `_running()` 的页面身份判定改为探测服务标识（如 `/api/auth/status` 或 `/api/state` 返回中的 `version` + 服务特征）或匹配实际标题；保持 8765 固定端口与 headless 逻辑不变；不改 HTTP/WS 契约。
- **可能影响**：若他程序占用 8765 且伪造响应，需保留「非 Jarvis 占用时不得误判为已运行」的负向保障；标题若变更需同步更新检测。
- **回归测试**：启动后重复执行 `launch.pyw` 断言仅唤起窗口、进程数不增、无 `WinError 10048`；负向测未启动、异常标题页面、8765 被他程序占用；测正常关闭与异常退出后重启。
- **回滚方案**：保留 `launch.pyw` 原始 blob（HEAD `e0171d8`）与冻结快照，必要时单文件恢复并重跑入口回归。
- **验收标准**：正/负向全通过，日志无端口冲突，窗口唤起行为经人工确认。
- **授权请求**：AUTH-01（启动器修复实施授权）。

## FP-02 / AUTH-02 · 门禁脚本身份头（对应 D-03）

- **问题根因**：`gate_on_verify.py:34,48` 固定 `FINAL_TAG` 并把 tag commit 打印为「代码 commit」。
- **修改文件**：`.uishot/gate_on_verify.py`（测试脚本，非生产代码）。
- **修改范围**：日志头改为输出 `git rev-parse HEAD`、分支、版本字符串、tag 与 HEAD 差异；保留 14 项门禁断言与配置隔离逻辑不变。
- **影响 / 回归 / 回滚**：仅影响日志身份标注；复跑 14/14 且身份头与被测 HEAD 一致；保留原脚本副本以便回滚。
- **授权请求**：AUTH-02（测试脚本修订授权，不得在修订前以脚本输出宣称身份准确）。

## FP-03 · 长稳与采样器增强（对应 D-04 / D-05 / D-11 / D-12）

- **执行条件**：23:00 后受控窗口、其他高负载程序停歇、使用独立 `--data-dir` 或独立配置根（不共享 `E:/Jarvis/data`）。
- **方案**：三个独立 8h 周期（app + blank 对照），固定 7 形态 30s 轮换与 5 次打断一次；采样器按稳定 PID 归因 Renderer Private，补充 ArrayBuffer/SharedArrayBuffer、GPU 资源字节数、CDP GC 前后 JS Heap；记录干扰控制与异常恢复。
- **验收**：三周期分别报告，阈值沿用既定口径（连续 3 周期，每周期增量 ≤80 MB 且 0.5h 后斜率 ≤2.5 MB/h），中断周期不计完成；不拼接为连续 24h。
- **授权请求**：AUTH-03（受控长稳窗口与采样器增强授权）。

## FP-04 / AUTH-04 · `purge()` 调用者授权绑定（对应 D-06）

- **问题根因**：`SovereignGuard.purge_credentials()` 只校验 L4 令牌与墓碑，无运行时调用者身份认证绑定；`CredentialStore.purge()` 清空全表且未写主 `AuditLog` 成功记录。
- **修改文件**：`jarvis/core/sovereign.py` 及主用户会话/确认链路；需 Owner 先裁定授权模型（门禁会话 + 主用户确认共同授权）。
- **修改范围**：入口增加经过认证的 `caller_session`/`principal` 并与 `token.subject`（主用户）和当前门禁态绑定；保持「独立凭证不阻止主用户清空/自毁」红线；墓碑先于清空并在主 `AuditLog` 记录成功审计。
- **负向 / 正向回归**：持有效 L4 令牌但非主用户会话必须拒绝；主用户会话 + 有效 L4 允许清空且先记墓碑；`test_reserve.py` 37/37、L4 探针 16/16、审计链 `verify().ok == True`。
- **回滚**：HEAD 冻结快照单文件回滚 + 重跑 L4 测试。
- **授权请求**：AUTH-04（授权模型裁定 + 代码修复 + L4 真实执行链路前置审批，**三者独立**）。

## FP-05 / AUTH-05 · ComfyUI 六项安全修复（对应 D-07）

- **问题根因**：见 `COMFYUI-SECURITY-STATUS-REASSESSMENT.md` C-01～C-06。
- **修改文件**：`jarvis/core/comfy.py`（配置解析、授权、资源准入、路径解析、审计字段）；可能涉及 `tests/test_reserve.py` 新增用例。
- **逐项最小修复**：`urlparse` 字面量回环 host 校验；`free_vram_mb` 必填；`l4_scope_ok` 改为经验证的 `SovereignToken` 并绑定 `workflow_id`；`risk` 白名单；`output_dir` `resolve()` 前缀与重解析点二次拒绝；`allow_custom_nodes` 贯通 `submit` 与审计。
- **回归**：六项各正负向单测 + 隔离探针；保持 `comfyui_enabled=false` 关闭态 37/37 回归；启用前另做沙箱与资源限额演练。
- **授权请求**：AUTH-05（六项修复授权；真实执行需另次审批，当前保持 `false`）。

## FP-06 / AUTH-06 · 正式交付认证切换（对应 D-08）

- **方案**：在正式交付的独立配置中显式设 `require_auth = true`（不直接改仓库开发配置用于测试），复验 14/14 门禁与界面风险提示条消失。
- **授权请求**：AUTH-06（正式交付/部署切换授权）。

## FP-07 / AUTH-07 · 测试隔离与路径根（对应 D-12）

- **方案**：所有独立副本测试强制传 `--data-dir <隔离目录>` 或使用独立 `[paths] root` 配置；运行前后比对 `E:/Jarvis/data` 文件清单与哈希；如需调整 `config.toml:7` 的绝对路径根，另立变更与迁移评估（本轮不建议直接改动）。
- **授权请求**：AUTH-07（测试隔离规范；配置根变更需单独授权）。

## FP-08 / AUTH-08 · 审计链断点只读调查（对应 D-13）

- **方案**：只读比对 `E:\Jarvis\data\audit.jsonl` 第 104 行前后 `prev/mac`，结合历史备份/日志判断是人工删除、换序还是程序缺陷；**严禁重写、补齐或删除历史审计记录**。
- **授权请求**：AUTH-08（调查授权；任何修复/重签需 Owner 单独裁定）。

---

## 优先级建议（供 Owner 决策，非实施顺序承诺）

1. **P0 安全前置**：AUTH-04（`purge()` 调用者绑定）、AUTH-05（ComfyUI 六项）、AUTH-06（正式认证切换）、AUTH-08（审计链断点调查）。
2. **P1 可靠性**：AUTH-01（启动器单实例）、AUTH-03（HEAD 长稳与采样器增强）、AUTH-07（测试隔离）。
3. **P2 证据口径**：AUTH-02（门禁脚本身份头）。

**停止条件：** 以上全部方案均未实施；等待 GPT 独立复审与 Owner 书面授权。
