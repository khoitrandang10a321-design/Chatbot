"""Mở giao diện local và quản lý tiến trình mô hình đi kèm."""

import json
import os
import socket
import subprocess
import sys
import time
import webbrowser
from urllib.request import ProxyHandler, build_opener

from backend.app.paths import CACHE_DIR, ROOT

API = "http://127.0.0.1:8000"
MODEL_API = "http://127.0.0.1:8089"
MODEL_NAME = "legal-local"
OPENER = build_opener(ProxyHandler({}))


def get_json(url):
    try:
        with OPENER.open(url, timeout=0.75) as response:
            return json.load(response)
    except (OSError, ValueError):
        return {}


def port_busy(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def start_model():
    if port_busy(8089):
        return None
    cache = CACHE_DIR / "llama"
    executable = cache / "bin" / "llama-server.exe"
    weights = cache / "model.gguf"
    if not (executable.is_file() and weights.is_file()):
        print("Chua co mo hinh local. Chatbot se hien cau tra loi tham khao.")
        return None
    log = cache / "server.log"
    with log.open("ab") as handle:
        return subprocess.Popen(
            [str(executable), "--model", str(weights), "--alias", MODEL_NAME,
             "--host", "127.0.0.1", "--port", "8089", "--ctx-size", "4096",
             "--threads", "8", "--parallel", "1", "--n-gpu-layers", "0"],
            cwd=executable.parent,
            stdout=handle,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )


def wait_for_api(process):
    for _ in range(30):
        if get_json(API + "/api/health"):
            return True
        if process.poll() is not None:
            break
        time.sleep(0.4)
    return False


def stop_owned(process):
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def main():
    if port_busy(8000):
        if get_json(API + "/api/health"):
            start_model()
            webbrowser.open(API)
            return 0
        print("Cong 8000 dang duoc ung dung khac su dung.")
        return 1

    model = start_model()
    server = None
    try:
        env = {**os.environ, "LANGSMITH_TRACING": "false", "LANGCHAIN_TRACING_V2": "false"}
        server = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", "8000"],
            cwd=ROOT,
            env=env,
        )
        if not wait_for_api(server):
            print("Khong khoi dong duoc giao dien chatbot.")
            return 1
        print("Mo chatbot tai http://127.0.0.1:8000/")
        webbrowser.open(API)
        return server.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        stop_owned(server)
        stop_owned(model)


if __name__ == "__main__":
    raise SystemExit(main())
