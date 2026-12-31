# DLOS 工程可靠性、测试基线与已知问题收敛｜交付包说明

**任务编号：** `DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02`
**任务性质：** Owner 正式批准执行的工程可靠性核验、当前版本测试、启动链路验证、长稳测试、已知风险复核、证据整理（**非新功能开发、非架构升级**）
**执行方：** 开发 ｜ **审查方：** GPT ｜ **最终决策权：** Owner
**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`（版本字符串 `0.35.8`；历史 tag `v0.35.8 → 6be35dc0552ed5daf01a59b7eec2023b00fc3d7f` 不得替代 HEAD）
**采集时间：** 2026-12-31 21:23–21:55 GMT+8

---

## 1. 一句话结论

当前 HEAD `e0171d8` 在全量回归（**29/29 测试文件 PASS**）与正式门禁（**14/14 PASS**，隔离 `require_auth=true`）层面是可靠的；但单实例检测经真实行为复现为**确认失效**（重复启动触发端口冲突 `WinError 10048`），`purge()` 调用者身份绑定与 ComfyUI 六项安全问题**仍未闭环**，生产配置仍为 `require_auth=false`，共享审计文件 `audit.jsonl` 完整性校验**第 104 行失败**，且 **3×8h 长稳周期 `NOT_EXECUTED`**（排期与干扰控制条件不满足）。本任务未修改任何生产代码、测试标准或安全开关。

## 2. 交付物清单（14 份可读文件 + 1 份全量 ZIP）

| # | 文件 | 核心内容 |
| --- | --- | --- |
| 1 | `README.md` | 本说明、结论、复验入口 |
| 2 | `ENGINEERING-IDENTITY-AND-TEST-BASELINE.md` | WP-01：四范围分离、HEAD/tag/关键文件 SHA、环境与解释器 |
| 3 | `FULL-REGRESSION-REPORT.md` | WP-02：`--all` 29/29、3 次运行记录与环境诊断、证据缺口 |
| 4 | `FORMAL-GATE-VERIFICATION.md` | WP-03：隔离 `require_auth=true` 14/14、门禁口径与脚本身份标注缺陷 |
| 5 | `STARTUP-AND-SINGLE-INSTANCE-VERIFICATION.md` | WP-04：真实启动、6 路由同一主舞台、单实例误判复现、关闭与重启 |
| 6 | `STABILITY-AND-RESOURCE-OBSERVATION-REPORT.md` | WP-05：3×8h `NOT_EXECUTED`、6 分钟短时预观察与指标分离 |
| 7 | `PURGE-AUTHORIZATION-BOUNDARY-AUDIT.md` | WP-06：调用链、六维授权区分、L4 探针 16/16、未闭环点 |
| 8 | `COMFYUI-SECURITY-STATUS-REASSESSMENT.md` | WP-07：六项安全问题逐项复核、`comfyui_enabled=false` 保持 |
| 9 | `PRODUCTION-CONFIGURATION-AND-SECURITY-BASELINE.md` | WP-08：四开关、默认值、优先级与错误配置绕过分析 |
| 10 | `DEFECT-AND-EVIDENCE-REGISTER.md` | WP-09：统一缺陷登记（法定状态枚举）与证据索引 |
| 11 | `FIX-PROPOSALS-AND-AUTHORIZATION-REQUESTS.md` | 启动器、门禁脚本、安全整改的最小方案与授权请求 |
| 12 | `RISK-DEPENDENCY-AND-RETEST-PLAN.md` | 风险、依赖、复测计划与停止条件 |
| 13 | `MANIFEST.json` | 14 份文件 + 全部 `evidence/` 原始证据逐件 SHA-256；自身 `self_reference=true, sha256=null` |
| 14 | `SHA256SUMS.txt` | 13 份正文与清单文件的标准 `sha256sum` 校验（不含自身） |
| 15 | `04-archive/DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02.zip` | 全量交付 ZIP（含上述 14 文件 + `evidence/` + 复现脚本；不含 990 MB `test-copy/` 完整克隆与 `.git`） |

## 3. 证据目录（`evidence/`）

- `evidence/wp01/identity.json`：身份、23 个关键文件 SHA、四范围分离、环境信息。
- `evidence/wp02/`：`full-regression-run1.log`、`run2.log`、`run3.log`（29/29）、三份运行元数据、`interpreter-verification.txt`。
- `evidence/wp03/`：`formal-gate-run1.log`、`run-meta.txt`。
- `evidence/wp04/`：`startup-test.json`（run1）、`run2-startup-test.json`、4 组 `app*.log` 快照。
- `evidence/wp05/`：`r402-short-leak.jsonl`、`short-soak-analysis.json`、`short-soak.log`、`short-soak-meta.txt`、`server-8843.log`。
- `evidence/wp06/`：`l4-probe.log`、`l4-probe-20261231-134535.json`。
- `evidence/scripts/`：只读复制的原始门禁/探针脚本及本轮采集/分析/清单与 ZIP 构建脚本（共 7 个，逐件 SHA 见 MANIFEST；历史采样器 `.uishot/leak_soak.py` 在 `test-copy/.uishot/` 内，SHA `ee953243…a6f332aa`）。
- `test-copy/`：独立 HEAD 克隆（709 tracked 文件，仅在工作站本地保留，不纳入 ZIP；`core.autocrlf=false`，tracked diff 0 B）。

## 4. 复核命令

```bash
cd "C:/Users/SHAONVDEMENG/Desktop/DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02"
sha256sum -c SHA256SUMS.txt
```

源工作区只读确认：

```bash
cd "C:/Users/SHAONVDEMENG/Desktop/Jarvis"
git rev-parse HEAD            # e0171d8d45b189ed1034cab2a69570ecee786b44
git diff | wc -c              # 0
git diff --cached | wc -c     # 0
```

## 5. 重要披露：测试隔离边界

`config.toml:7` 写死 `[paths] root = "E:/Jarvis"`，因此独立代码副本在 WP-04/WP-05 启动服务时**共享了 `E:/Jarvis/data` 数据目录**，并在审计日志尾部追加了 3 条「启动 / features」记录（mtime 2026-12-31 21:37）。未删除、未修改任何历史审计记录；该共享根路径及审计链第 104 行断点已登记为 D-12/D-13。后续正式长稳必须使用独立 `--data-dir` 或隔离配置。

## 6. 停止条件

本任务交付后立即停止；不自行实施启动器修复、`purge()` 修复、ComfyUI 整改、生产认证配置修改、视觉引擎重构或新媒介实施。等待 GPT 独立复审与 Owner 裁定。本包通过仅表示可靠性核验与证据整理完成，**不代表 S1.5.1 封板、Phase 2 整体 PASS 或 G2/P1/生产/Phase 3 授权**。
