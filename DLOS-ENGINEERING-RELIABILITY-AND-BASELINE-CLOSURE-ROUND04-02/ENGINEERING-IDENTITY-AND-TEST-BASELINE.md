# 工程身份与测试基线锁定报告（WP-01）

**任务编号：** `DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02`
**原始证据：** `evidence/wp01/identity.json`（14,477 B，SHA 见 MANIFEST）

---

## 1. 实时基线核验（不沿用前序审计记录）

| 项 | 本任务开始实测 | 与前序记录对照 |
| --- | --- | --- |
| 分支 | `master` | 一致 |
| HEAD | `e0171d8d45b189ed1034cab2a69570ecee786b44`（2026-12-19 17:54:50 +0800，`docs: establish 《Digital Life OS：曙光计划——数字生命承载环境总纲》… no code changes, no tag`） | 与任务基线一致，**允许继续测试** |
| 版本字符串 | `jarvis/__init__.py:9` `__version__ = "0.35.8"` | 一致（与 HEAD 非同一身份） |
| 历史 tag `v0.35.8` | `6be35dc0552ed5daf01a59b7eec2023b00fc3d7f` | HEAD 在其后 5 个提交，含 `5420c76` 的 11 个 UI 改动；不得替代 HEAD |
| 全部 tag（9 个） | `v0.34-baseline 7fce9bb2`、`v0.35-s1 46d12f2f`、`v0.35-s1.5 d2345033`、`v0.35-s1.5-rework 2cbadd0f`、`v0.35-s1.5-rework-r1 53e5432d`、`v0.35-s1.6-reserve 2aa84363`、`v0.35.6 2a511132`、`v0.35.7 7a6cc5f7`、`v0.35.8 6be35dc0` | 完整采集 |
| tracked / 差异 | 709 文件；工作树 diff **0 B**；index diff **0 B** | 一致 |
| untracked | **5,172** 文件：`deliver` 4,483、`"deliver`（含中文引号路径）684、`q12` 4、`tests` 1 | 一致；未清理、未覆盖 |

## 2. 四范围分离

| 范围 | 实际路径/身份 | 本轮用途 |
| --- | --- | --- |
| A. Owner 指定工程基线 | `master @ e0171d8`（`0.35.8`） | 唯一测试代码身份 |
| B. 开发活跃工作区 | `C:\Users\SHAONVDEMENG\Desktop\Jarvis` | 全程只读；未写入测试输出 |
| C. 独立测试副本 | `C:\Users\SHAONVDEMENG\Desktop\DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02\test-copy` | `git clone --no-hardlinks` 709 tracked 文件；`core.autocrlf=false`；tracked diff 0 B；加入 4 个被 `.gitignore` 忽略的历史测试脚本（门禁/探针/采样器） |
| D. 历史交付与归档 | `Jarvis\deliver\**`、`DLOS-VISUAL-BASELINE-FREEZE-ROUND04-01\`、`DLOS-ENGINEERING-PARALLEL-READINESS-ROUND04-01\` 等 | 只读参照，不修改、不清理 |

## 3. 关键文件身份（源工作区与独立副本）

采集覆盖 23 个关键生产/测试/配置文件，见 `evidence/wp01/identity.json` 的 `key_files`。结论：

- **全部 23 个文件的源工作区与副本在 Git 规范化（`CRLF→LF`）后均逐字节等于 `git show HEAD:<path>` 原始 blob**（`all_key_canonical_identical_to_head = true`）。
- 逐字节相同 **14/23**；另外 **9/23** 仅因 Windows `core.autocrlf=true` 产生 EOL 差异（源为 CRLF、副本为 LF），非内容差异。
- 4 个被忽略的历史测试脚本在源与副本逐字节一致：`.uishot/gate_on_verify.py` `6330fcec…8434f56a`、`.uishot/l4_probe.py` `ec08d785…d53aece983e5c2fdc84`（后三字见清单）、`.uishot/leak_soak.py` `ee953243…a6f332aa`（在副本内）、`tools/ui_shot.py`（tracked）。

## 4. 运行环境、测试工具与依赖

| 项 | 实测值 |
| --- | --- |
| OS | `Windows-11-10.0.26300-SP0`，Python `3.13.14 (cpython-313)`（测试实际执行解释器 `C:\Users\SHAONVDEMENG\.workbuddy-ai\binaries\python\versions\3.13.12\python.exe`） |
| GPU / 驱动 | AMD Radeon RX 9070 XT，驱动 `32.0.32029.2010`；辅助 AMD Radeon(TM) Graphics，驱动 `32.0.21045.20006`；显示 `2560x1440` |
| 浏览器 | Edge/Chrome：`Google Chrome 159.0.8154.113`；headless 采样 UA `HeadlessChrome/159.0.0.0 … Edg/159.0.0.0`；WebGL `ANGLE (AMD, AMD Radeon RX 9070 XT, D3D11 vs_5_0 ps_5_0)` |
| 第三方依赖 | `E:\0\pydeps`（`jarvis/security/deps.py:CANDIDATES` 首选），numpy 2.5.5 / cv2 5.1.0（cp313 ABI）；模型后端 `llamacpp-server`（`Qwen3-8B`） |
| 启动参数 | 全量回归 `-X utf8 tests/run_all.py --all`；门禁 `-X utf8 .uishot/gate_on_verify.py`；启动 `-X utf8 launch.pyw`（`JARVIS_HEADLESS=1`）；采样 `-X utf8 .uishot/leak_soak.py r402-short app 0.1 9342 r402` |
| 开始前进程/端口 | 无 Jarvis 服务监听 8000–9000；存在用户其他 `msedge`/`msedgewebview2`/`node` 进程（干扰控制受限，见 WP-05） |

**依赖 ABI 诊断（保留三次真实运行记录）：** `E:\0\pydeps` 的 numpy 为 `cp313` 编译；用 Python 3.12（`E:\9\Python3.12\python.exe` 或 `E:\9\ai-venv\Scripts\python.exe`）运行会因 ABI 不匹配导致 27/29 测试文件导入失败（`evidence/wp02/full-regression-run1.log`、`run2.log`）。改用匹配的 Python 3.13.14 后全量通过。此为**测试环境解释器选择问题**，非生产代码缺陷，但已登记为 D-02。

## 5. 测试前后工作区差异

| 时点 | 源 `Jarvis` tracked diff | 源 HEAD | 副本 tracked diff | 副本 HEAD |
| --- | ---: | --- | ---: | --- |
| 开始前 | 0 B | `e0171d8` | 0 B | `e0171d8` |
| 交付前复核 | 0 B | `e0171d8` | 0 B | `e0171d8` |

**披露：** `config.toml:7` 写死 `root = "E:/Jarvis"`，使独立副本在启动服务时共享 `E:/Jarvis/data`（详见 `README.md` §5 与 D-12/D-13）。未修改生产代码，未删除历史数据。
