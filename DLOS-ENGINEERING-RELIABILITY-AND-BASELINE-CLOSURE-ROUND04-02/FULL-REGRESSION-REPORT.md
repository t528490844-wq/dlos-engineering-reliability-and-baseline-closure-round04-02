# 当前 HEAD 全量回归报告（WP-02）

**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`
**测试入口：** `python -X utf8 tests/run_all.py --all`（`tests/run_all.py:18-47` FAST 28 文件 + `SLOW=["test_e2e.py"]` 共 29；单文件超时 600s，E2E 900s）
**有效解释器：** `C:\Users\SHAONVDEMENG\.workbuddy-ai\binaries\python\versions\3.13.12\python.exe`（Python 3.13.14 / cpython-313，`E:\0\pydeps`）

---

## 1. 统计总表（严格区分口径）

| 类别 | 数量 | 说明 |
| --- | ---: | --- |
| 测试文件总数 | 29 | 28 FAST + 1 E2E；与历史 `final-run-meta.json` 清单一致 |
| **PASS** | **29 / 29 文件** | `full-regression-run3.log` 1394 行，末尾「29 个测试文件全部通过」，进程退出码 **0**；断言级 `  PASS  ` 行 457 条、`[ok]` 行 393 条 |
| **FAIL** | 0 | 日志中无 `[FAIL]` / `FAIL` 测试失败行（2 条 `PASS …心跳超时` 为预期负向用例文本） |
| **BLOCKED** | 0 | 最终有效运行无阻断 |
| **SKIPPED** | 0 | `run_all.py` 无跳过机制；无 skip 记录 |
| **NOT_EXECUTED** | 0（就 29 文件而言） | 全量入口覆盖 29/29；其他未覆盖范围见 §4 |
| **NOT_VERIFIABLE** | — | 29 文件之外：真实长稳、真实声学端到端、视觉目视签字见对应报告 |

> 说明：`run1`/`run2` 因解释器 ABI 不匹配导致 27/29 导入失败，属于**环境诊断记录**，不计入当前 HEAD 的功能 PASS/FAIL 结论；原始日志完整保留，未删除失败样本。

## 2. 三次运行实录（复测次数与原因）

| 运行 | 解释器 | 结果 | 退出码 | 原始证据 |
| --- | --- | --- | ---: | --- |
| run1 | `E:\9\Python3.12\python.exe` 3.12.10 | 27/29 文件导入失败：`ImportError: numpy C-extensions failed`（`E:\0\pydeps` 含 `_multiarray_umath.cp313-win_amd64.pyd`） | 1 | `evidence/wp02/full-regression-run1.log`（108,875 B）、`run-meta.txt` |
| run2 | `E:\9\ai-venv\Scripts\python.exe` 3.12.10 | 同 run1，确认 `ensure_deps()` 总是把 `E:\0\pydeps` 插到 `sys.path[0]`，3.12 无法覆盖 | 1 | `evidence/wp02/full-regression-run2.log`（109,015 B）、`run2-meta.txt` |
| **run3（有效）** | `…\3.13.12\python.exe` 3.13.14 | **29/29 全部通过** | **0** | `evidence/wp02/full-regression-run3.log`（66,387 B）、`run3-meta.txt`、`interpreter-verification.txt` |

运行时间：run3 始于 2026-12-31 21:30:18 +0800，结束 21:32:21 +0800（约 123 s，含真实模型 E2E）。

## 3. 历史测试与当前测试差异

| 项 | 历史 `final-run-meta.json` | 本轮 run3 | 差异分析 |
| --- | --- | --- | --- |
| 锚定身份 | `code_commit = head_at_run = 6be35dc` / `tag = v0.35.8` | `HEAD = e0171d8`（独立副本） | **身份不同**：HEAD 含 `5420c76` 的 11 个 `jarvis/ui/**` 改动；本轮是首次在 HEAD 上取得 `--all` 全量通过证据 |
| 文件数 | FAST 28、`--all` 29 | 28 / 29 | 一致，无增删测试文件 |
| RESERVE / PROBE / GATE | 37/37、16/16、14/14 | 本轮单独复验：L4 探针 16/16（WP-06）、门禁 14/14（WP-03）；`test_reserve.py` 含于 FAST 28 | 一致 |
| 环境 | 2026-12-19 运行（同机 RX 9070 XT） | 2026-12-31，Python 3.13.14 + `E:\0\pydeps` cp313 | 解释器版本/依赖 ABI 与历史存在差异，已如实记录 |

## 4. 证据缺口与覆盖边界（不得计为 PASS）

1. 自动化套件**不覆盖**真实视觉目视验收（V2/V3 视觉不通过、S1.5.1 暂不封板）。
2. **不覆盖** 3×8h 长稳与 Renderer Private 当前 HEAD 斜率（WP-05 `NOT_EXECUTED`）。
3. **不覆盖**真实声学端到端；V2/V3 录屏静音（`audio:false`）。
4. **不覆盖** ComfyUI 真实 HTTP 生成与 L4 真实执行链路（均关闭）。
5. `tests/test_shapes.py` 静态锁定单一渲染路径（历史耦合审计已记录）。
6. `launch.pyw` 单实例检测无自动化用例（WP-04 通过独立脚本实测确认失效）。

## 5. 结论

在当前 HEAD `e0171d8` 与匹配运行环境（Python 3.13.14 + `E:\0\pydeps`）下，既有全量回归 **29/29 PASS**；所有失败仅发生在解释器 ABI 不匹配的诊断运行中并已保留原始日志。该结论仅针对本轮 29 个测试文件与上述环境，不外推至长稳、视觉、安全执行链路或未来架构能力。
