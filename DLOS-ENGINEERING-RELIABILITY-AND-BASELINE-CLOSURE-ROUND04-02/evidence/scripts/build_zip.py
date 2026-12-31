# -*- coding: utf-8 -*-
"""构建全量交付 ZIP（仅含 14 交付文件 + evidence/，0 目录项），并写外部身份。"""
from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
ARCHIVE_DIR = ROOT / "04-archive"
ZIP = ARCHIVE_DIR / "DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02.zip"
SIDECAR = ARCHIVE_DIR / "EXTERNAL-ARCHIVE-IDENTITY.json"


def main() -> None:
    manifest = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8"))
    members = [e["path"] for e in manifest["files"] if not e.get("self_reference")]
    expected = manifest["counts"]["readable_reports"] + 1 + manifest["counts"]["evidence_files"]
    assert len(members) == expected, (len(members), expected)
    ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel in sorted(members):
            z.write(ROOT / rel, arcname=rel)
    with zipfile.ZipFile(ZIP, "r") as z:
        assert z.testzip() is None
        names = z.namelist()
        assert len(names) == len(members) and all(not n.endswith("/") for n in names)
        for e in manifest["files"]:
            if e.get("self_reference"):
                continue
            b = z.read(e["path"])
            assert len(b) == e["bytes"] and hashlib.sha256(b).hexdigest() == e["sha256"], e["path"]
    zb = ZIP.read_bytes()
    ident = {
        "schema": "dlos.engineering-reliability.round04-02.external-archive-identity.v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "archive_name": ZIP.name,
        "archive_path": str(ZIP),
        "archive_size_bytes": len(zb),
        "archive_sha256": hashlib.sha256(zb).hexdigest(),
        "member_count": len(members),
        "directory_entry_count": 0,
        "self_reference": False,
        "note": "ZIP SHA-256 intentionally stored only outside the archive to avoid circular hash dependency; test-copy/ (990 MB full git clone) excluded.",
    }
    SIDECAR.write_text(json.dumps(ident, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(ident, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
