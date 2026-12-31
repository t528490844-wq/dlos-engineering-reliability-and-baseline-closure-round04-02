# 长稳与资源稳定性观察报告（WP-05）

**测试代码身份：** `master @ e0171d8d45b189ed1034cab2a69570ecee786b44`
**原始证据：** `evidence/wp05/r402-short-leak.jsonl`（31,141 B）、`short-soak-analysis.json`、`short-soak.log`、`short-soak-meta.txt`、`server-8843.log`

---

## 1. 3×8h 长稳结论：NOT_EXECUTED（推迟）

按任务书 §5.2「长时间测试尽量安排在用户当地时间 23:00 后开始」及 §5.3「测试与开发活跃工作发生冲突应推迟」，本轮开始时为 **2026-12-31 21:23 +0800**，且存在用户其他活动进程（多个 `msedge`/`msedgewebview2`/`node`），干扰控制条件不满足；三个独立 8h 周期共需 ≥24 h 连续排期，无法在本任务会话内完成。

因此 **3×8h 三个周期均如实记 `NOT_EXECUTED`，未拼接、未缩短冒充、未给出 8h 泄漏斜率 PASS/FAIL 结论**。历史「Renderer Private +1.94 MB/h（+34.5 MB/8h）」锚 `73079fe`/`v0.35.8`，仅作线索，**不得认定为当前 HEAD 速率**（D-11 `NOT_VERIFIABLE`）。

## 2. 已执行的 6 分钟固定口径短时预观察（非 8h 周期）

| 项 | 实测 |
| --- | --- |
| 场景与服务 | 独立副本 `app.py --port 8843 --no-browser`；`/?space=presence`；无头 Edge `--headless=new`、1440×900 dpr1、`--enable-gpu --use-angle=d3d11` |
| GPU | `ANGLE (AMD, AMD Radeon RX 9070 XT (0x00007550) Direct3D11 vs_5_0 ps_5_0, D3D11)` |
| 采样器 | 历史 `.uishot/leak_soak.py`（SHA `ee953243…a6f332aa`，逐字节复制，未改动）；页面侧每 2 s 采样、进程侧启动与每 300 s 拆解；固定 7 形态 30 s 轮换 + 每 5 次打断一次 |
| 时长与样本 | 362.5 s；21,874 帧；182 条页面采样；109 次 >20 ms hitch；0 次拉取错误；14 次场景切换；覆盖 8 状态与 7 形态键 |
| FPS | min 57.4 / 中位 60.0 / max 61.3 |
| JS Heap | 首 42.7 MB → 末 43.2 MB（区间 40.79–43.47 MB） |
| `renderer.info.memory` | geometries 4→4（max 4）、textures 15→15（max 15）、programs 14→14（max 14）；draw calls 首值 19 |
| DOM 节点 | 首末值见 `short-soak-analysis.json` |
| GPU Dedicated Usage | 384.4 MB → 370.7 MB（Δ −13.7 MB） |
| Renderer Working Set（主渲染进程） | 156.9 MB → 168.9 MB |
| 结束清理 | `POST /api/shutdown` 200；专用于 `jarvis-leak-r402` profile 的 msedge 进程已终止；8843/9342/8765 端口释放 |

## 3. 资源指标分离与采样器局限（诚实边界）

| 指标 | 本轮是否采集 | 口径与限制 |
| --- | --- | --- |
| Renderer Private | 采集（进程级 `PrivateMemorySize64`） | **PID 归因不稳定**：t=0 的 renderer 子进程数量与 t=301.9 不同（全部 renderer Private 合计 272.4 → 129.8 MB，主进程最大 WS 选取在两次采样可能指向不同 PID）；由此得出的单一「主 renderer +15.7 MB」**不得作为泄漏结论**，标 `NOT_VERIFIABLE`（D-05） |
| GPU 显存（Dedicated Usage） | 采集（`\GPU Process Memory(pid_*)\Dedicated Usage`） | 384.4 → 370.7 MB，短时波动，无长时趋势判断 |
| JS Heap | 采集（`performance.memory.usedJSHeapSize`） | 未做 CDP 强制 GC 前后对照（短时未采 `listeners` 节点，因阈值 1800 s） |
| ArrayBuffer / SharedArrayBuffer | **未采集** | 历史采样器页面侧无该字段，登记为缺口 |
| GPU Buffer / 纹理字节数 | **未采集** | 仅有 `renderer.info.memory` 的 geo/tex/prog **对象计数**，非字节数 |
| 进程总内存 | 采集（browser / gpu-process / renderer / utility 的 WS 与 Private） | 见 `r402-short-leak.jsonl` 的 `proc` 记录 |
| 稳态 / 过渡 / 清场差异 | **未采集** | 短时预观察无清场阶段；blank 对照周期未运行，采样器自身误差 `NOT_VERIFIABLE` |

## 4. 分析与停止条件

短时预观察证明：当前 HEAD 在 RX 9070 XT / D3D11 下可稳定运行 6 分钟并完成 14 次形态切换，FPS 中位 60.0、0 拉取错误、`renderer.info.memory` 对象计数恒定；**但这不能替代 3×8h 长稳，也不能证明无泄漏**。正式长稳须另排 23:00 后受控窗口，使用独立 `--data-dir` 或隔离配置、固定场景与采样器（补充 ArrayBuffer/SharedArrayBuffer 与稳定 PID 归因），按三个独立 8h 周期分别报告并保留原始日志。
