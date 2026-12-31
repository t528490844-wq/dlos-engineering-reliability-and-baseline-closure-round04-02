# -*- coding: utf-8 -*-
"""WP-01 只读身份与环境采集；输出 evidence/wp01/identity.json。"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
SRC = Path(r"C:\Users\SHAONVDEMENG\Desktop\Jarvis")
COPY = ROOT / "test-copy"
OUT = ROOT / "evidence" / "wp01" / "identity.json"

KEY_FILES = [
    "jarvis/ui/echo.js", "jarvis/ui/stage.js", "jarvis/ui/index.html",
    "jarvis/ui/app.js", "jarvis/ui/rings.js", "jarvis/ui/holo.js",
    "jarvis/ui/shapes/index.js", "jarvis/ui/shapes/abstract_humanoid.js",
    "jarvis/server/app.py", "jarvis/core/sovereign.py", "jarvis/core/comfy.py",
    "jarvis/config.py", "jarvis/__init__.py", "config.toml",
    "tests/run_all.py", "tests/test_e2e.py", "tests/test_shapes.py",
    "tests/test_reserve.py", "launch.pyw", "app.py", "Jarvis.bat",
    "ENGINEERING_RULES.md", "docs/曙光计划-数字生命承载环境总纲.md",
]


def sh(*args: str, cwd: Path | None = None) -> str:
    try:
        return subprocess.run(list(args), cwd=str(cwd or SRC), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60).stdout.strip()
    except Exception as e:  # pragma: no cover
        return f"<error:{type(e).__name__}:{e}>"


def sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def git_identity(p: Path) -> dict:
    return {
        "head": sh("git", "rev-parse", "HEAD", cwd=p),
        "branch": sh("git", "branch", "--show-current", cwd=p),
        "head_subject": sh("git", "log", "-1", "--format=%s", cwd=p),
        "head_date": sh("git", "log", "-1", "--format=%ci", cwd=p),
        "tracked_count": len(sh("git", "ls-files", cwd=p).splitlines()),
        "tracked_diff_bytes": len(sh("git", "diff", cwd=p).encode("utf-8")),
        "staged_diff_bytes": len(sh("git", "diff", "--cached", cwd=p).encode("utf-8")),
        "untracked_count": len(sh("git", "ls-files", "--others", "--exclude-standard", cwd=p).splitlines()),
        "version_string": next((ln.split("=", 1)[1].strip().strip('"')
                                for ln in (p / "jarvis/__init__.py").read_text(encoding="utf-8").splitlines()
                                if ln.startswith("__version__")), None),
    }


def main() -> None:
    tags = {}
    for line in sh("git", "for-each-ref", "--format=%(refname:short) %(objectname)", "refs/tags").splitlines():
        parts = line.split()
        if len(parts) == 2:
            tags[parts[0]] = parts[1]
    untracked = sh("git", "ls-files", "--others", "--exclude-standard").splitlines()
    dist = Counter(x.split("/")[0] for x in untracked)
    key = {}
    for rel in KEY_FILES:
        a, b = SRC / rel, COPY / rel
        ab = a.read_bytes() if a.is_file() else None
        bb = b.read_bytes() if b.is_file() else None
        blob = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=str(SRC), capture_output=True,
                              check=True).stdout
        key[rel] = {
            "source_bytes": a.stat().st_size if ab is not None else None,
            "source_sha256": sha(a),
            "copy_bytes": b.stat().st_size if bb is not None else None,
            "copy_sha256": sha(b),
            "head_blob_sha256": hashlib.sha256(blob).hexdigest(),
            "byte_identical": (ab == bb) if (ab is not None and bb is not None) else None,
            "canonical_identical_to_head": (
                (ab.replace(b"\r\n", b"\n") == blob) and (bb.replace(b"\r\n", b"\n") == blob)
            ) if (ab is not None and bb is not None) else None,
        }
    harness = {
        ".uishot/gate_on_verify.py": {
            "source_sha256": sha(SRC / ".uishot/gate_on_verify.py"),
            "copy_sha256": sha(COPY / ".uishot/gate_on_verify.py"),
            "tracked_in_source": False,
            "note": "untracked historical test harness, copied verbatim into ignored test-copy/.uishot",
        },
        ".uishot/l4_probe.py": {
            "source_sha256": sha(SRC / ".uishot/l4_probe.py"),
            "copy_sha256": sha(COPY / ".uishot/l4_probe.py"),
            "tracked_in_source": False,
            "note": "untracked historical test harness, copied verbatim into ignored test-copy/.uishot",
        },
    }
    data = {
        "schema": "dlos.round04-02.wp01-identity.v1",
        "captured_local": datetime.now().astimezone().isoformat(),
        "captured_utc": datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "baseline_expected_head": "e0171d8d45b189ed1034cab2a69570ecee786b44",
        "source_active_workspace": git_identity(SRC),
        "independent_test_copy": git_identity(COPY),
        "tags": tags,
        "untracked_top_level_distribution": dict(dist.most_common()),
        "untracked_total": len(untracked),
        "key_files": key,
        "untracked_test_harness": harness,
        "environment": {
            "os": platform.platform(),
            "os_release": platform.release(),
            "python_executable": sys.executable,
            "python_version": sys.version.replace("\n", " "),
            "gpu_query": sh("nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"),
            "chrome_version": sh("/c/Program Files/Google/Chrome/Application/chrome.exe", "--version"),
            "display_resolution_reported_by_wmi": "2560x1440 (AMD Radeon RX 9070 XT, driver 32.0.32029.2010)",
            "display_resolution_note": "WMI Win32_VideoController; 辅助显示 AMD Radeon(TM) Graphics 32.0.21045.20006",
        },
        "four_scope_separation": {
            "A_owner_baseline": "master @ e0171d8d45b189ed1034cab2a69570ecee786b44 (version string 0.35.8; tag v0.35.8 -> 6be35dc is historical)",
            "B_developer_active_workspace": str(SRC),
            "C_independent_test_copy": str(COPY),
            "D_historical_deliverables_and_archives": str(SRC / "deliver") + " (read-only reference; 5,167 untracked items under deliver/v035/s151/)",
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "source_head": data["source_active_workspace"]["head"],
        "copy_head": data["independent_test_copy"]["head"],
        "all_key_byte_identical": all(v["byte_identical"] for v in key.values()),
        "all_key_canonical_identical_to_head": all(v["canonical_identical_to_head"] for v in key.values()),
        "harness_identical": all(h["source_sha256"] == h["copy_sha256"] for h in harness.values()),
        "untracked_top": dict(list(dist.most_common())[:6]),
        "out": str(OUT),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
