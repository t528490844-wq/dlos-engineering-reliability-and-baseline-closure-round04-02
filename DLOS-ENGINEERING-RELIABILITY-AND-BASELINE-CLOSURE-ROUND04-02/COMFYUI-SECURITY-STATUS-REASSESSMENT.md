# ComfyUI 六项安全问题状态复核（WP-07）

**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`
**代码位置：** `jarvis/core/comfy.py`、`config.toml:328-331`
**当前开关：** `[reserve] comfyui_enabled = false`（保持）；未启用、未发起任何生成任务、未修改连接配置、未调用本地/远程 API

---

## 1. 六项逐项复核

| 编号 | 原始发现 | 当前代码位置 | 当前状态 | 触发条件 | 影响范围 | 开关状态 | 修复建议 | 验证方法 | 启用前置条件 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| C-01 | endpoint `startswith` 前缀绕过 | `comfy.py:90-93` `if k == "endpoint" and not (v.startswith("http://127.0.0.1") or v.startswith("http://localhost") or v.startswith("http://[::1]")): continue` | **仍存在（CONFIRMED）** | 启用后配置 `http://127.0.0.1.evil.example` 等前缀匹配外域 | 越权外发到伪回环域名 | `false` | 用 `urlparse` 解析并严格校验 host 字面量 `127.0.0.1` / `localhost` / `::1` + scheme/http；非法值显式拒绝并记审计 | 正负向单测含 `127.0.0.1.evil.example`、`localhost.evil`、`http://[::1]:8188` | 六项全修 + 授权 |
| C-02 | `free_vram_mb=None` 跳过准入 | `comfy.py:337-352` `if free_vram_mb is not None: verdict = admit_resources(...)` | **仍存在（CONFIRMED）** | `submit(free_vram_mb=None)` 默认参数 | 绕过显存准入导致 OOM、挤占主对话显存 | `false` | `free_vram_mb` 必填且非负整数，无法获取时拒绝对接并说明原因 | 缺参/负值/不足/充足四类单测 | 同上 |
| C-03 | `l4_scope_ok` 布尔信任 | `comfy.py:180-217` `authorize(..., l4_scope_ok: bool = False)`；`submit` 直接传入 `l4_scope_ok` | **仍存在（CONFIRMED）** | 调用方传 `l4_scope_ok=True` 直接覆盖风险/审核拒绝 | 伪造 L4 覆盖，执行未审核工作流 | `false` | 改为接收已验证的 `SovereignToken` 并逐字段校验 `workflow_id`/action/target/有效期/消费态，禁止裸 bool 放行 | 有效令牌、错 workflow_id、过期、伪造 bool 正负向单测 | 同上 + L4 授权模型裁定 |
| C-04 | `risk` 无白名单 | `WorkflowSpec.risk` 直接参与 `AuthResult` 返回；`WorkflowRegistry.register` 未校验枚举 | **仍存在（CONFIRMED）** | 注册 `risk="none"` 等任意字符串 | 绕过按风险等级触发的确认层 | `false` | 强制 `risk ∈ {"L0","L1","L2","L3","L4"}`（按现有策略枚举），非法值拒绝注册 | 枚举正负向单测 + 审计链核验 | 同上 |
| C-05 | `output_dir` 绝对路径/符号链接未校验 | `comfy.py:169` 仅拒绝路径片段 `".."`；`ComfyConfig.output_dir` 默认 `data/comfy_out` | **仍存在（CONFIRMED）** | 注册绝对路径、符号链接或重解析点指向受控目录外 | 越权写文件 | `false` | `Path.resolve()` 后校验始终位于受控根内，并在解析点二次拒绝符号链接/重解析点 | 绝对路径、符号链接、`..`、合法相对路径单测 | 同上 |
| C-06 | `allow_custom_nodes` 授权参数遗漏 | `comfy.py:180` `authorize` 有 `allow_custom` 参数，但 `ComfyService.submit` L345 调用 `authorize(workflow_id, l4_scope_ok=l4_scope_ok)` 未传递；`ComfyAdapter.info()` L330 仅声明字段 | **仍存在（CONFIRMED）** | 启用后含自定义节点工作流的授权判定缺少调用方参数与审计字段 | 授权上下文不完整、审计不可追溯 | `false` | 在 `submit` 签名、L4 授权绑定与审计记录中贯通 `allow_custom_nodes`，遵循「仅允许进入确认，不自动执行」 | 端到端授权与审计字段断言 | 同上 |

## 2. 实现成熟度与现状

- `ComfyAdapter` 仅为接口约束，方法抛 `NotImplementedError`；无真实 HTTP 执行链路。
- `tests/test_reserve.py`（37/37，含于本轮 FAST 28）仅覆盖关闭态与接口约束，**不覆盖真实 HTTP 执行**。
- `config.toml:330` `comfyui_enabled = false`，且 `ReserveFlags._truthy` 将非法值一律视为「关」、`unknown` 键记录不静默放行（见 WP-08）。

## 3. 结论

六项安全问题**全部仍存在**，与历史 `L4-S1.6-核验与P1缺陷修复报告.md` §5.3 一致；「功能关闭」只意味着当前无执行面，**不得表述为已修复**（D-07 `CONFIRMED` / `FIX_AUTHORIZATION_REQUIRED`）。本任务未启用 ComfyUI、未发起任何生成请求、未修改连接配置。
