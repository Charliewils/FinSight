#!/usr/bin/env python3
"""一键本地演示：FastAPI :8000 + Streamlit :8600。

用法（仓库根目录）:
    .venv/bin/python scripts/start.py
    # 或直接：
    python scripts/start.py   # 若存在 .venv 会自动切到虚拟环境
"""
from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API_HOST = os.environ.get("API_HOST", "127.0.0.1")
API_PORT = int(os.environ.get("API_PORT", "8000"))
UI_PORT = int(os.environ.get("UI_PORT", "8600"))
API_BASE = f"http://{API_HOST}:{API_PORT}"
UI_URL = f"http://{API_HOST}:{UI_PORT}"
DETECTIVE_URL = f"{API_BASE}/static/market_detective/"


def _port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex((host, port)) == 0


def _pids_on_port(port: int) -> list[str]:
    try:
        out = subprocess.check_output(
            ["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return []
    return [p.strip() for p in out.splitlines() if p.strip()]


def _ensure_ports_free() -> None:
    """启动前检查端口；被占用时打印明确提示后退出。"""
    busy: list[tuple[str, int, list[str]]] = []
    for name, port in (("API", API_PORT), ("UI", UI_PORT)):
        if _port_in_use(port) or _port_in_use(port, "0.0.0.0"):
            busy.append((name, port, _pids_on_port(port)))
    if not busy:
        return
    print("端口已被占用，无法启动：", file=sys.stderr)
    for name, port, pids in busy:
        who = f" PID {', '.join(pids)}" if pids else ""
        print(f"  · {name} :{port}{who}", file=sys.stderr)
    print(
        "处理方式：关掉上次的 start.py（Ctrl+C），或执行：\n"
        f"  kill {' '.join(pid for _, _, pids in busy for pid in pids)}".rstrip()
        + "\n"
        "也可换端口：UI_PORT=8601 API_PORT=8001 .venv/bin/python scripts/start.py",
        file=sys.stderr,
    )
    raise SystemExit(1)


def _prefer_venv_python() -> None:
    """若当前不在项目 .venv 内，自动用 .venv/bin/python 重新执行本脚本。"""
    venv_python = ROOT / ".venv" / "bin" / "python"
    if not venv_python.is_file():
        return
    try:
        in_venv = Path(sys.prefix).resolve() == (ROOT / ".venv").resolve()
    except Exception:
        in_venv = False
    if in_venv:
        return
    if Path(sys.executable).resolve() == venv_python.resolve():
        return
    print(f"→ 检测到系统 Python，切换到虚拟环境: {venv_python}")
    os.execv(str(venv_python), [str(venv_python), str(Path(__file__).resolve()), *sys.argv[1:]])


def _spawn(cmd: list[str], *, name: str) -> subprocess.Popen:
    env = os.environ.copy()
    env.setdefault("API_BASE", API_BASE)
    print(f"→ 启动 {name}: {' '.join(cmd)}")
    return subprocess.Popen(
        cmd,
        cwd=str(ROOT),
        env=env,
        stdout=sys.stdout,
        stderr=sys.stderr,
    )


def _wait_http(url: str, timeout_s: float = 45.0) -> bool:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.5) as resp:
                if 200 <= resp.status < 500:
                    return True
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(0.4)
    return False


def main() -> int:
    # 避免后台/管道启动时横幅长时间缓冲不显示
    try:
        sys.stdout.reconfigure(line_buffering=True)  # type: ignore[attr-defined]
        sys.stderr.reconfigure(line_buffering=True)  # type: ignore[attr-defined]
    except Exception:
        pass

    _prefer_venv_python()
    if not (ROOT / "backend" / "main.py").exists():
        print("请在 FinSight 仓库根目录运行：.venv/bin/python scripts/start.py", file=sys.stderr)
        return 1

    _ensure_ports_free()

    py = sys.executable
    reload = os.environ.get("FINSIGHT_RELOAD", "").strip() in {"1", "true", "yes"}
    api_cmd = [
        py, "-m", "uvicorn", "backend.main:app",
        "--host", API_HOST, "--port", str(API_PORT),
    ]
    if reload:
        api_cmd.append("--reload")
    api = _spawn(api_cmd, name="API")
    ui = _spawn(
        [
            py, "-m", "streamlit", "run", "frontend/app.py",
            "--server.port", str(UI_PORT),
            "--server.headless", "true",
            "--browser.gatherUsageStats", "false",
        ],
        name="UI",
    )

    procs = [("API", api), ("UI", ui)]

    def _shutdown(*_args) -> None:
        print("\n正在停止…")
        for _, proc in procs:
            if proc.poll() is None:
                proc.terminate()
        for _, proc in procs:
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()

    signal.signal(signal.SIGINT, _shutdown)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _shutdown)

    print("等待服务就绪…")
    api_ok = _wait_http(f"{API_BASE}/docs")
    ui_ok = _wait_http(UI_URL)

    print()
    print("=" * 52)
    print("FinSight 已启动" if api_ok and ui_ok else "FinSight 启动中（部分服务未就绪）")
    print(f"  前端面板   {UI_URL}")
    print(f"  API 文档   {API_BASE}/docs")
    print(f"  行情侦探   {DETECTIVE_URL}")
    print("  停止：Ctrl+C")
    print("=" * 52)
    print()

    try:
        while True:
            for name, proc in procs:
                code = proc.poll()
                if code is not None:
                    print(f"{name} 已退出（code={code}），正在关闭其余进程…")
                    _shutdown()
                    return code or 1
            time.sleep(0.5)
    except KeyboardInterrupt:
        _shutdown()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
