"""Starts the API with a given Python and measures its peak memory under worst-case load.

Run: .venv\\Scripts\\python.exe tools\\measure_memory.py .venv-deploy\\Scripts\\python.exe
"""
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
import psutil

ROOT = Path(__file__).resolve().parent.parent
PORT = 8765
URL = f"http://127.0.0.1:{PORT}"


def main():
    python = sys.argv[1] if len(sys.argv) > 1 else sys.executable
    env = {**os.environ, "API_KEY": "", "DRY_RUN": "true"}
    proc = subprocess.Popen(
        [python, "-m", "uvicorn", "app.main:app", "--port", str(PORT), "--log-level", "warning"],
        cwd=ROOT, env=env,
    )
    p = psutil.Process(proc.pid)
    peak = {"rss": 0}
    stop = threading.Event()

    def sample():
        while not stop.is_set():
            try:
                rss = sum(x.memory_info().rss for x in [p, *p.children(recursive=True)])
                peak["rss"] = max(peak["rss"], rss)
            except psutil.Error:
                pass
            time.sleep(0.05)

    threading.Thread(target=sample, daemon=True).start()
    try:
        for _ in range(120):
            try:
                if httpx.get(f"{URL}/health", timeout=2).json()["status"] == "ok":
                    break
            except httpx.HTTPError:
                time.sleep(0.5)
        print("health:", httpx.get(f"{URL}/health").json())
        idle = peak["rss"]

        long_text = "you are a terrible person and " * 150  # > 512 tokens, gets truncated
        t = time.perf_counter()
        httpx.post(f"{URL}/predict/batch", json={"texts": [long_text] * 64}, timeout=300).raise_for_status()
        worst_s = time.perf_counter() - t
        t = time.perf_counter()
        r = httpx.post(f"{URL}/predict", json={"text": "I will kill you"}, timeout=60)
        single_ms = (time.perf_counter() - t) * 1000
        time.sleep(0.3)

        print(f"result: {r.json()['label']} ({r.json()['confidence']})")
        print(f"memory after startup : {idle / 1e6:.0f} MB")
        print(f"peak memory (worst)  : {peak['rss'] / 1e6:.0f} MB")
        print(f"64 long texts        : {worst_s:.1f} s")
        print(f"one short comment    : {single_ms:.0f} ms")
    finally:
        stop.set()
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    main()
