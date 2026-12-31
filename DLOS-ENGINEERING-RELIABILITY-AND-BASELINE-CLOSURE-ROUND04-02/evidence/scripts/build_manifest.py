# -*- coding: utf-8 -*-
"""确定性生成 SHA256SUMS.txt 与 MANIFEST.json（严格 DAG，无互哈希环路）。"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
REPORTS = [
    "README.md",
    "ENGINEERING-IDENTITY-AND-TEST-BASELINE.md",
    "FULL-REGRESSION-REPORT.md",
    "FORMAL-GATE-VERIFICATION.md",
    "STARTUP-AND-SINGLE-INSTANCE-VERIFICATION.md",
    "STABILITY-AND-RESOURCE-OBSERVATION-REPORT.md",
    "PURGE-AUTHORIZATION-BOUNDARY-AUDIT.md",
    "COMFYUI-SECURITY-STATUS-REASSESSMENT.md",
    "PRODUCTION-CONFIGURATION-AND-SECURITY-BASELINE.md",
    "DEFECT-AND-EVIDENCE-REGISTER.md",
    "FIX-PROPOSALS-AND-AUTHORIZATION-REQUESTS.md",
    "RISK-DEPENDENCY-AND-RETEST-PLAN.md",
]

def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def entry(rel: str, category: str) -> dict:
    p = ROOT / rel
    b = p.read_bytes()
    return {"path": rel, "category": category, "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}

def main() -> None:
    evidence = sorted(
        p.relative_to(ROOT).as_posix()
        for p in (ROOT / "evidence").rglob("*")
        if p.is_file() and p.name not in ("SHA256SUMS.txt", "MANIFEST.json")
    )
    report_entries = [entry(r, "report") for r in REPORTS]
    evidence_entries = [entry(r, "evidence") for r in evidence]
    sums_lines = [f"{e['sha256']}  {e['path']}" for e in report_entries + evidence_entries]
    (ROOT / "SHA256SUMS.txt").write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")
    sums_entry = entry("SHA256SUMS.txt", "checksum")
    manifest = {
        "schema": "dlos.engineering-reliability.round04-02.manifest.v1",
        "task_id": "DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "test_code_identity": {
            "branch": "master",
            "head": "e0171d8d45b189ed1034cab2a69570ecee786b44",
            "version_string": "0.35.8",
            "historical_tag": "v0.35.8",
            "historical_tag_commit": "6be35dc0552ed5daf01a59b7eec2023b00fc3d7f",
        },
        "identity_chain": {
            "type": "strict-DAG",
            "order": ["12 reports + evidence files", "SHA256SUMS.txt", "MANIFEST.json (self sha256=null)", "external ZIP sidecar"],
            "self_reference": True,
            "archive_sha256": None,
            "archive_note": "Final ZIP is stored in 04-archive/ outside the archive; its SHA-256 is recorded only in external identity.",
        },
        "counts": {
            "readable_reports": len(REPORTS),
            "verification_files": 2,
            "deliverable_files": len(REPORTS) + 2,
            "evidence_files": len(evidence_entries),
            "sha256sums_entries": len(sums_lines),
            "manifest_verified_entries": len(report_entries) + 1 + len(evidence_entries),
        },
        "verification_summary": {
            "full_regression": "29/29 PASS (run3, HEAD e0171d8, Python 3.13.14)",
            "formal_gate": "14/14 PASS (isolated require_auth=true)",
            "l4_probe": "16/16 PASS",
            "startup_single_instance": "CONFIRMED_FALSE_NEGATIVE; duplicate launch WinError 10048",
            "stability_3x8h": "NOT_EXECUTED",
            "short_observation": "362.5 s, 182 page samples, NOT an 8h cycle",
            "production_code_modified": False,
            "safety_switches_modified": False,
        },
        "files": report_entries + [sums_entry] + evidence_entries + [{
            "path": "MANIFEST.json", "category": "self", "bytes": None, "sha256": None,
            "self_reference": True, "note": "Self hash intentionally null to avoid circular hash dependency.",
        }],
        "stop_condition": "Deliver complete report package, then stop; await GPT independent review and Owner decision. No production fix implemented.",
    }
    (ROOT / "MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(manifest["counts"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
