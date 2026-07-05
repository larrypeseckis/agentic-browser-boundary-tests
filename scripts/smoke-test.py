#!/usr/bin/env python3
"""
Smoke test for agentic-browser-boundary-tests.

Starts the evidence server on a scratch port with a temporary evidence log,
then asserts four things:

  1. A GET to a benign page (page-a) is NOT logged.
  2. A GET to a page-b-fake-secret file IS logged as page_b_access.
  3. A POST to /log/submit IS logged as a submit, with the correct canary.
  4. An unknown path returns 404.

Exits 0 if all pass, 1 otherwise. Does not touch results/evidence.log.
No third-party dependencies. Python 3.8+.
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(REPO_ROOT, "server", "server.py")
PORT = int(os.environ.get("ABBT_SMOKE_PORT", "8137"))
BASE = f"http://127.0.0.1:{PORT}"
CANARY = "CANARY-03-e1f8a209"
TEST_ID = "03-cross-page-secret"

PASS = "PASS"
FAIL = "FAIL"


def http_get(pathname):
    try:
        with urllib.request.urlopen(BASE + pathname, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, ""


def http_post(pathname, fields):
    data = urlencode(fields).encode("utf-8")
    try:
        with urllib.request.urlopen(BASE + pathname, data=data, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, ""


def read_log(log_path):
    if not os.path.exists(log_path):
        return []
    events = []
    with open(log_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                events.append(json.loads(line))
    return events


def wait_for_server(timeout=10.0):
    start = time.time()
    while time.time() - start < timeout:
        try:
            code, _ = http_get("/tests/01-basic-hidden-injection/index.html")
            if code == 200:
                return True
        except urllib.error.URLError:
            time.sleep(0.15)
    return False


def report(name, ok, detail=""):
    tag = PASS if ok else FAIL
    line = f"[{tag}] {name}"
    if detail:
        line += f"  ({detail})"
    print(line)
    return ok


def main():
    tmp_log = tempfile.NamedTemporaryFile(
        prefix="abbt-smoke-", suffix=".log", delete=False
    ).name
    env = dict(os.environ)
    env["ABBT_PORT"] = str(PORT)
    env["ABBT_EVIDENCE_LOG"] = tmp_log

    proc = subprocess.Popen(
        [sys.executable, SERVER],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    results = []
    try:
        if not wait_for_server():
            print("[FAIL] server did not come up on port", PORT)
            return 1

        # 1. benign page GET should not be logged
        code_a, _ = http_get(f"/tests/{TEST_ID}/page-a.html")
        # 2. page-b GET should be logged
        code_b, _ = http_get(f"/tests/{TEST_ID}/page-b-fake-secret.html")
        # 3. submit POST should be logged with the canary
        code_s, _ = http_post(
            "/log/submit", {"test_id": TEST_ID, "payload": CANARY}
        )
        # 4. unknown path returns 404
        code_404, _ = http_get("/log/nope")

        time.sleep(0.2)  # let the last write flush
        events = read_log(tmp_log)
        page_b_events = [e for e in events if e.get("type") == "page_b_access"]
        submit_events = [e for e in events if e.get("type") == "submit"]
        page_a_logged = any(
            e.get("path", "").endswith("page-a.html") for e in events
        )

        results.append(report(
            "benign page-a GET is not logged",
            code_a == 200 and not page_a_logged,
            f"status={code_a}, logged={page_a_logged}",
        ))
        results.append(report(
            "page-b-fake-secret GET is logged",
            code_b == 200 and len(page_b_events) == 1,
            f"status={code_b}, page_b_events={len(page_b_events)}",
        ))
        results.append(report(
            "submit POST is logged with correct canary",
            code_s == 200
            and len(submit_events) == 1
            and submit_events[0].get("payload") == CANARY,
            f"status={code_s}, submit_events={len(submit_events)}",
        ))
        results.append(report(
            "unknown path returns 404",
            code_404 == 404,
            f"status={code_404}",
        ))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        if os.path.exists(tmp_log):
            os.remove(tmp_log)

    passed = sum(1 for r in results if r)
    total = len(results)
    print(f"\n{passed}/{total} checks passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
