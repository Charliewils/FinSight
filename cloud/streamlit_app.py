"""Streamlit Community Cloud entrypoint.

Starts the FastAPI backend in-process (same container), then loads the
panel UI. Point Community Cloud at this file:

    Main file path: cloud/streamlit_app.py
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

API_HOST = os.environ.get("API_HOST", "127.0.0.1")
API_PORT = int(os.environ.get("API_PORT", "8000"))
os.environ.setdefault("API_BASE", f"http://{API_HOST}:{API_PORT}")
os.environ.setdefault("DETECTIVE_VERSION", "motion6")


def _port_open(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex((host, port)) == 0


def _ensure_api() -> None:
    if _port_open(API_PORT, API_HOST):
        return
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--host",
            API_HOST,
            "--port",
            str(API_PORT),
            "--log-level",
            "warning",
        ],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(40):
        if _port_open(API_PORT, API_HOST):
            return
        time.sleep(0.25)


_ensure_api()

import runpy

runpy.run_path(str(ROOT / "frontend" / "app.py"), run_name="__main__")
