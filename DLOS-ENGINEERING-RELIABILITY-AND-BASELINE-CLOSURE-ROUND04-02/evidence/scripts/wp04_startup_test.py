# -*- coding: utf-8 -*-
"""WP-04 主入口与单实例真实行为验证（仅在独立测试副本运行，不改生产代码）。"""
from __future__ import annotations

import ctypes
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
COPY = ROOT / "test-copy"
OUT = ROOT / "evidence" / "wp04"
OUT.mkdir(parents=True, exist_ok=True)
PY = sys.executable
PORT = 8765
BASE = f"http://127.0.0.1:{PORT}"
LOG = COPY / "logs" / "app.log"


def http_get(path: str, timeout: float = 5.0):
    try:
        with urllib.request.urlopen(BASE + path, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)
    except Exception as e:
        return -1, f"{type(e).__name__}: {e}".encode(), {}


RUN_ID = "run2"


def http_post(path: str, body: dict | None = None, timeout: float = 10.0):
    data = json.dumps(body or {}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(BASE + path, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:
        return -1, f"{type(e).__name__}: {e}".encode()


def wait_alive(timeout: float = 90.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        code, body, _ = http_get("/", timeout=2)
        if code == 200:
            return True, time.time() - t0
        time.sleep(0.5)
    return False, time.time() - t0


def port_open() -> bool:
    import socket
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=1):
            return True
    except OSError:
        return False


def load_launch():
    spec = importlib.util.spec_from_file_location("launch_test_copy", COPY / "launch.pyw")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def log_snapshot(name: str) -> str:
    text = LOG.read_text(encoding="utf-8", errors="replace") if LOG.is_file() else ""
    p = OUT / name
    p.write_text(text, encoding="utf-8")
    return f"evidence/wp04/{name}"


def main() -> None:
    result = {
        "schema": "dlos.round04-02.wp04-startup.v1",
        "captured_local": datetime.now().astimezone().isoformat(),
        "test_copy_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(COPY),
                                         capture_output=True, text=True, check=True).stdout.strip(),
        "python": PY,
        "port": PORT,
        "checks": {},
    }
    # 静态入口核对
    result["checks"]["static_entries"] = {
        "Jarvis.bat": (COPY / "Jarvis.bat").read_text(encoding="utf-8", errors="replace").strip(),
        "app.py": (COPY / "app.py").read_text(encoding="utf-8", errors="replace")[:800],
        "launch.pyw_running_marker": '<title>Jarvis</title>',
        "index_html_title": re.search(r"<title>(.*?)</title>", (COPY / "jarvis/ui/index.html").read_text(encoding="utf-8")).group(1),
        "page_for_paths": ["/", "/index.html", "/life", "/life.html", "/presence", "/presence.html"],
    }
    desktop_lnk = Path(r"C:\Users\SHAONVDEMENG\Desktop\Jarvis.lnk")
    result["checks"]["desktop_shortcut"] = {
        "path": str(desktop_lnk),
        "exists": desktop_lnk.is_file(),
        "bytes": desktop_lnk.stat().st_size if desktop_lnk.is_file() else None,
        "mtime": datetime.fromtimestamp(desktop_lnk.stat().st_mtime).isoformat() if desktop_lnk.is_file() else None,
        "target": "NOT_VERIFIABLE (COM/WScript.Shell blocked by security policy; no safe read performed)",
    }
    result["checks"]["port_8765_free_before"] = not port_open()

    # 第一次真实启动：launch.pyw headless
    env = dict(os.environ)
    env["JARVIS_HEADLESS"] = "1"
    env["PYTHONUTF8"] = "1"
    p1 = subprocess.Popen([PY, "-X", "utf8", str(COPY / "launch.pyw")], cwd=str(COPY),
                          env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    alive, secs = wait_alive(90)
    result["checks"]["first_launch"] = {
        "pid": p1.pid, "server_alive": alive, "startup_wait_s": round(secs, 2),
        "port_open": port_open(),
    }
    if not alive:
        result["checks"]["first_launch"]["log_snapshot"] = log_snapshot(RUN_ID + "-app-launch-failed.log")
        (OUT / (RUN_ID + "-startup-test.json")).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result["checks"]["first_launch"], ensure_ascii=False))
        return

    # 路由一致性
    routes = {}
    expected = (COPY / "jarvis/ui/index.html").read_bytes()
    for path in ("/", "/index.html", "/life", "/life.html", "/presence", "/presence.html"):
        code, body, hdrs = http_get(path)
        title = re.search(rb"<title>(.*?)</title>", body)
        routes[path] = {
            "http_status": code,
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "title": title.group(1).decode("utf-8", "replace") if title else None,
            "byte_identical_to_head_index_html": body == expected,
        }
    result["checks"]["routes"] = routes

    # _running 实际行为
    launch_mod = load_launch()
    result["checks"]["running_detection_on_live_server"] = {
        "expected_marker": launch_mod._running.__code__.co_consts,
        "actual_return": launch_mod._running(PORT),
        "conclusion": "CONFIRMED_FALSE_NEGATIVE" if launch_mod._running(PORT) is False else "DETECTED",
    }

    # 重复启动实际行为（仅屏蔽 MessageBoxW 弹窗，不改任何业务逻辑或代码文件）
    before_log_len = LOG.stat().st_size if LOG.is_file() else 0
    patched = """
import ctypes, runpy, sys
ctypes.windll.user32.MessageBoxW = lambda *a, **k: 1
sys.argv = ['launch.pyw']
runpy.run_path(sys.argv[0] if False else r'%s', run_name='__main__')
""" % str(COPY / "launch.pyw")
    p2 = subprocess.run([PY, "-X", "utf8", "-c", patched], cwd=str(COPY), env=env,
                        capture_output=True, text=True, timeout=60)
    after_log = LOG.read_text(encoding="utf-8", errors="replace") if LOG.is_file() else ""
    new_log = after_log[before_log_len:]
    result["checks"]["duplicate_launch"] = {
        "exit_code": p2.returncode,
        "stdout": p2.stdout[-500:],
        "stderr": p2.stderr[-500:],
        "new_log_excerpt": new_log[-1500:],
        "first_server_still_alive": http_get("/")[0] == 200,
        "modal_dialog_shimmed": "ctypes.windll.user32.MessageBoxW -> no-op (test harness only; no production change)",
    }
    result["checks"]["log_after_duplicate"] = log_snapshot(RUN_ID + "-app-after-duplicate.log")

    # 正常关闭：/api/shutdown
    code, body = http_post("/api/shutdown")
    try:
        p1.wait(timeout=20)
    except subprocess.TimeoutExpired:
        p1.terminate()
        p1.wait(timeout=10)
    time.sleep(1)
    result["checks"]["shutdown"] = {
        "http_status": code, "response": body.decode("utf-8", "replace")[:300],
        "launch_process_exit_code": p1.returncode, "port_open_after": port_open(),
    }
    result["checks"]["log_after_shutdown"] = log_snapshot(RUN_ID + "-app-after-shutdown.log")

    # 异常后重新启动恢复
    env2 = dict(env)
    p3 = subprocess.Popen([PY, "-X", "utf8", str(COPY / "launch.pyw")], cwd=str(COPY),
                          env=env2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    alive2, secs2 = wait_alive(90)
    result["checks"]["restart_after_shutdown"] = {
        "pid": p3.pid, "server_alive": alive2, "startup_wait_s": round(secs2, 2),
    }
    if alive2:
        code2, _ = http_post("/api/shutdown")
        try:
            p3.wait(timeout=20)
        except subprocess.TimeoutExpired:
            p3.terminate()
            p3.wait(timeout=10)
        result["checks"]["restart_after_shutdown"]["shutdown_status"] = code2
        result["checks"]["restart_after_shutdown"]["port_open_after"] = port_open()
    result["checks"]["log_final"] = log_snapshot(RUN_ID + "-app-final.log")

    (OUT / (RUN_ID + "-startup-test.json")).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "first_launch": result["checks"]["first_launch"],
        "routes_all_index": all(v["byte_identical_to_head_index_html"] for v in routes.values()),
        "running_detection": result["checks"]["running_detection_on_live_server"]["actual_return"],
        "duplicate_exit": p2.returncode,
        "shutdown": result["checks"]["shutdown"],
        "restart": result["checks"]["restart_after_shutdown"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
