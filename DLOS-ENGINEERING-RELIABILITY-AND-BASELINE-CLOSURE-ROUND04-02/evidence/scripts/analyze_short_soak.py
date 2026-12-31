# -*- coding: utf-8 -*-
"""WP-05 短时预观察原始 jsonl 只读分析（严禁外推 8h 斜率）。"""
from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = ROOT / "evidence" / "wp05" / "r402-short-leak.jsonl"
OUT = ROOT / "evidence" / "wp05" / "short-soak-analysis.json"

recs = [json.loads(ln) for ln in SRC.read_text(encoding="utf-8").splitlines() if ln.strip()]
meta = next(r for r in recs if r["kind"] == "meta")
end = next(r for r in recs if r["kind"] == "end")
procs = [r for r in recs if r["kind"] == "proc"]
pages = [r for r in recs if r["kind"] == "page"]
samples = [s for r in pages for s in r["samples"]]

# page sample columns (leak_soak.py INSTRUMENT):
# 0 t, 1 fps, 2 renderMs, 3 frameMaxMs, 4 frameN, 5 hitch20, 6 hitch33, 7 hitch50,
# 8 morph, 9 calm, 10 state, 11 formKey, 12 calls, 13 lines, 14 heapMB, 15 dom,
# 16 geo, 17 tex, 18 prog, 19 passes, 20 step, 21 canvases, 22 hcCards, 23 holoLines, 24 interrupts
fps = [s[1] for s in samples if isinstance(s[1], (int, float)) and s[1] > 0]
heap = [s[14] for s in samples if isinstance(s[14], (int, float))]
dom = [s[15] for s in samples if isinstance(s[15], (int, float))]
geo = [s[16] for s in samples if isinstance(s[16], (int, float))]
tex = [s[17] for s in samples if isinstance(s[17], (int, float))]
prog = [s[18] for s in samples if isinstance(s[18], (int, float))]
calls = [s[12] for s in samples if isinstance(s[12], (int, float))]
steps = [s[20] for s in samples if isinstance(s[20], (int, float))]
states = sorted({s[10] for s in samples if s[10]})
forms = sorted({s[11] for s in samples if s[11]})


def summarize_proc(p):
    # 主 renderer 为该时刻 working set 最大的 renderer（页面渲染进程）
    rend = [x for x in p["procs"] if x["type"] == "renderer"]
    main = max(rend, key=lambda x: x["ws"]) if rend else None
    return {
        "t_s": p["t"], "ts": p["ts"], "gpu_dedicated_mb": p.get("gpu_mem_mb"),
        "renderer_private_main_mb": main["priv"] if main else None,
        "renderer_ws_main_mb": main["ws"] if main else None,
        "renderer_private_all_sum_mb": round(sum(x["priv"] for x in rend), 1),
        "browser_private_mb": next((x["priv"] for x in p["procs"] if x["type"] == "browser"), None),
        "gpu_process_private_mb": next((x["priv"] for x in p["procs"] if x["type"] == "gpu-process"), None),
    }


proc_series = [summarize_proc(p) for p in procs]
priv_main = [p["renderer_private_main_mb"] for p in proc_series if p["renderer_private_main_mb"] is not None]
gpu_ded = [p["gpu_dedicated_mb"] for p in proc_series if p["gpu_dedicated_mb"] is not None]

out = {
    "schema": "dlos.round04-02.wp05-short-observation.v1",
    "status": "SHORT_OBSERVATION_ONLY_NOT_8H_CYCLE",
    "duration_s": end["t"],
    "head": "e0171d8d45b189ed1034cab2a69570ecee786b44",
    "meta": {k: meta[k] for k in ("ts", "mode", "hours", "port", "profile", "url", "viewport", "gpu", "headless", "root_pid", "gpu_pid")},
    "end": {k: end[k] for k in ("t", "ts", "frames", "sum_ms", "hitches", "samples", "errs")},
    "page_samples_count": len(samples),
    "scene_switches": max(steps) if steps else None,
    "states_visited": states,
    "forms_visited": forms,
    "fps": {"min": min(fps) if fps else None, "median": statistics.median(fps) if fps else None, "max": max(fps) if fps else None},
    "js_heap_mb": {"first": heap[0] if heap else None, "last": heap[-1] if heap else None, "min": min(heap) if heap else None, "max": max(heap) if heap else None},
    "dom_nodes": {"first": dom[0] if dom else None, "last": dom[-1] if dom else None},
    "renderer_info_memory": {
        "geometries": {"first": geo[0] if geo else None, "last": geo[-1] if geo else None, "max": max(geo) if geo else None},
        "textures": {"first": tex[0] if tex else None, "last": tex[-1] if tex else None, "max": max(tex) if tex else None},
        "programs": {"first": prog[0] if prog else None, "last": prog[-1] if prog else None, "max": max(prog) if prog else None},
    },
    "draw_calls": {"first": calls[0] if calls else None, "max": max(calls) if calls else None},
    "proc_samples": proc_series,
    "renderer_private_main_delta_mb": round(priv_main[-1] - priv_main[0], 1) if len(priv_main) >= 2 else None,
    "gpu_dedicated_delta_mb": round(gpu_ded[-1] - gpu_ded[0], 1) if len(gpu_ded) >= 2 else None,
    "metrics_not_collected_in_short_run": [
        "ArrayBuffer / SharedArrayBuffer 分项（页面采样器未采集）",
        "GPU Buffer 与纹理资源分项（仅 renderer.info.memory 的 geo/tex/prog 计数，无字节数）",
        "8h 稳态/过渡/清场阶段差异（短时观察无清场阶段）",
        "采样器自身误差对照（未跑 blank 对照周期）",
    ],
    "conclusion": "SHORT_OBSERVATION_COMPLETED; 3x8h NOT_EXECUTED; no 8h leak slope inferred.",
}
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({
    "duration_s": out["duration_s"], "scene_switches": out["scene_switches"],
    "fps": out["fps"], "js_heap_mb": out["js_heap_mb"],
    "renderer_info_memory": out["renderer_info_memory"],
    "proc_samples": out["proc_samples"],
    "renderer_private_main_delta_mb": out["renderer_private_main_delta_mb"],
    "gpu_dedicated_delta_mb": out["gpu_dedicated_delta_mb"],
}, ensure_ascii=False, indent=2))
