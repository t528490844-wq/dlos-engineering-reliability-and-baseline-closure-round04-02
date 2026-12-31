# 正式配置与安全基线核对报告（WP-08）

**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`
**代码位置：** `config.toml`、`jarvis/config.py`、`jarvis/core/reserve_flags.py`、`jarvis/security/deps.py`

---

## 1. 四开关核对

| 开关 | 代码默认值 | `config.toml` 当前值 | 启动/契约行为 | 正式交付要求 | 当前是否满足正式交付 |
| --- | --- | --- | --- | --- | --- |
| `[security] require_auth` | `SecurityCfg.require_auth = True`（`config.py:65`，`sc.get("require_auth", True)` L159） | **`false`**（`config.toml:85`，注释明示仅为开发测试配置、正式必须 `true`） | `false` 时未解锁 HTTP/WS 不拦截，界面顶部橙色常驻风险提示；`true` 时 14/14 门禁已在本 HEAD 复验通过 | **`true`** | **否（D-08 CONFIRMED）** |
| `[reserve] sovereign_l4_enabled` | `False`（`ReserveFlags`） | `false`（L329） | 关闭时 `SovereignGuard.verify()` 返回 `normal`；不接执行链路 | 激活前须完成 `purge()` 调用者绑定 + Owner 单独授权 | 保持关闭 |
| `[reserve] comfyui_enabled` | `False` | `false`（L330） | 关闭时 `ComfyService.submit()` 抛 `ComfyDisabled`；`ComfyAdapter` 仅接口 | 六项安全问题全修 + Owner 单独授权 | 保持关闭 |
| `[reserve] self_learning_enabled` | `False` | `false`（L331） | 关闭时不启动空闲调度，不产草稿 | 独立授权 | 保持关闭 |

## 2. 配置加载行为与优先级

1. **文件优先于代码默认值**：`config.load(root_dir)` 读 `<root>/config.toml`；缺失段用默认值补齐，不因配置错误阻断启动（`config.py:120-160`）。因此代码默认 `require_auth=True` 会被开发 `config.toml:85` 的 `false` 覆盖。
2. **环境变量**：仅 `JARVIS_DEPS` 通过 `os.environ.setdefault("JARVIS_DEPS", str(paths.deps))` 注入，且已有环境变量优先（不会被配置文件覆盖）；`data_dir / models_dir / runtime_dir / deps_dir` 支持 `os.path.expandvars`。**不存在通过环境变量覆盖 `require_auth` 或三个 `[reserve]` 开关的路径**。
3. **路径根写死**：`config.toml:7` `root = "E:/Jarvis"`（绝对路径），导致从其他目录运行独立代码副本仍指向 `E:/Jarvis/data|models|runtime`。本轮测试因此共享数据目录（见 `README.md` §5、D-12）。
4. **预留开关逻辑**：`ReserveFlags.from_config` 对布尔/数字/字符串做 `_truthy`（无法识别值一律「关」），拼错键进入 `unknown` 而不静默放行；不热切换，需重启。

## 3. 错误配置绕过分析

| 情形 | 实际行为 | 是否绕过安全边界 |
| --- | --- | --- |
| `require_auth` 缺失 | 默认 `True`（fail-closed） | 否 |
| `require_auth = "false"`（字符串） | `bool("false") = True`（fail-closed） | 否 |
| `require_auth = false`（开发配置） | 关闭鉴权 | **是（交付态风险，D-08）**，但已有橙色常驻提示且门禁已在隔离 `true` 下验过 |
| `[reserve]` 拼错键 | 记入 `unknown`，开关仍默认关 | 否 |
| `[reserve]` 非法值（如 `"maybe"`） | `_truthy` 视为「关」 | 否（fail-closed） |
| `ComfyConfig.from_config` 非回环 endpoint | `continue` 静默忽略，回落到默认 `http://127.0.0.1:8188` | 不直接外发；但 `startswith` 允许 `http://127.0.0.1.evil.example`（C-01） |
| `JARVIS_DEPS` 指向 ABI 不匹配目录 | `ensure_deps()` 将候选目录插到 `sys.path[0]`，导入失败 | 否（导致测试阻断，非安全绕过；见 D-02） |

## 4. 正式交付强制要求

正式交付/部署必须使用 `require_auth = true` 的独立配置（不得直接改仓库开发配置用于本轮测试），并复验 14/14 门禁；三个 `[reserve]` 开关在各自安全前置条件完成并获 Owner 单独授权前必须保持 `false`。本任务未修改任何生产配置或安全开关。
