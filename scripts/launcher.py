#!/usr/bin/env python3
"""scripts/launcher.py

Cross-platform application launcher.

Launches:
- FastAPI backend (uvicorn)
- Next.js frontend (npm run dev)

Waits for readiness endpoints and then opens the browser.

All paths are resolved relative to the repository root (auto-detected).
"""

from __future__ import annotations

import os
import platform
import signal
import subprocess
import sys
import time
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import shutil

import requests


BACKEND_DIRNAME = "backend"
FRONTEND_DIRNAME = "frontend"


def _print_banner() -> None:
    print("=" * 58)
    print("Isometric Drawing → Automated MTO Generator")
    print("Application Launcher")
    print("=" * 58)


def _find_repo_root() -> Path:
    here = Path(__file__).resolve()
    scripts_dir = here.parent
    root = scripts_dir.parent
    if not (root / BACKEND_DIRNAME).exists() or not (root / FRONTEND_DIRNAME).exists():
        raise RuntimeError(f"Could not locate repository root from: {here}")
    return root


def _parse_env_file(path: Path) -> dict[str, str]:
    """Minimal .env parser (no variable expansion)."""
    data: dict[str, str] = {}
    if not path.exists():
        return data

    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if "=" not in s:
            continue
        k, v = s.split("=", 1)
        data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def _venv_python(backend_dir: Path) -> Path:
    venv_path = backend_dir / ".venv"
    if not venv_path.exists():
        raise RuntimeError("backend/.venv not found. Run python scripts/setup.py first.")

    if platform.system().lower().startswith("win"):
        return venv_path / "Scripts" / "python.exe"
    return venv_path / "bin" / "python"


def _wait_http(url: str, *, timeout_s: int = 60, interval_s: float = 1.0) -> None:
    deadline = time.time() + timeout_s
    last_exc: Optional[Exception] = None

    while time.time() < deadline:
        try:
            r = requests.get(url, timeout=5)
            if r.status_code >= 200 and r.status_code < 500:
                return
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
        time.sleep(interval_s)

    raise TimeoutError(f"Timed out waiting for {url}. Last error: {last_exc}")


def _port_in_use(url: str) -> bool:
    try:
        r = requests.get(url, timeout=3)
        return 200 <= r.status_code < 500
    except Exception:
        return False


def _require_executable(exe: str, *, label: str) -> str:
    path = shutil.which(exe)
    if not path:
        raise RuntimeError(f"{label} executable not found on PATH: {exe}. Run: node/npm install or restart your terminal.")
    return path


def _safe_popen(cmd: list[str], *, cwd: Path, name: str) -> subprocess.Popen:
    # Windows quirk: 'npm' often resolves to a .CMD shim (npm.CMD). Using the shim
    # directly via CreateProcess can fail with WinError 2.
    if platform.system().lower().startswith("win") and cmd:
        exe = cmd[0]
        if exe.lower().endswith("npm") or exe.lower() == "npm":
            cmd[0] = "npm.cmd"
    try:
        return subprocess.Popen(
            cmd,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
    except OSError as exc:
        raise RuntimeError(
            f"Failed to start {name}. Command not found or failed: {cmd}. OSError: {exc}"
        )


def _start_proc(handle_name: str, cmd: list[str], cwd: Path) -> ProcHandle:
    p = _safe_popen(cmd, cwd=cwd, name=handle_name)
    # If process exits immediately, grab initial output for diagnosis.
    time.sleep(0.2)
    if p.poll() is not None:
        out = _read_initial_output(p)
        raise RuntimeError(f"{handle_name} exited immediately. Output:\n{out}")
    return ProcHandle(name=handle_name, popen=p)


def _read_initial_output(p: subprocess.Popen, *, max_bytes: int = 8000, wait_s: float = 0.2) -> str:
    """Best-effort grab of early stdout/stderr to help diagnose startup failures."""
    if not p.stdout:
        return ""
    try:
        time.sleep(wait_s)
        data = p.stdout.read(max_bytes)
        return data or ""
    except Exception:
        return ""


@dataclass
class ProcHandle:
    name: str
    popen: subprocess.Popen


def _terminate_proc(handle: ProcHandle) -> None:
    if handle.popen.poll() is not None:
        return

    print(f"Stopping {handle.name}...")

    # Try graceful termination first.
    try:
        handle.popen.send_signal(signal.SIGINT)
    except Exception:
        pass

    try:
        handle.popen.wait(timeout=10)
        return
    except subprocess.TimeoutExpired:
        pass

    try:
        handle.popen.terminate()
    except Exception:
        pass

    try:
        handle.popen.wait(timeout=10)
    except subprocess.TimeoutExpired:
        try:
            handle.popen.kill()
        except Exception:
            pass


def main() -> None:
    _print_banner()

    repo_root = _find_repo_root()
    backend_dir = repo_root / BACKEND_DIRNAME
    frontend_dir = repo_root / FRONTEND_DIRNAME

    backend_venv_python = _venv_python(backend_dir)
    backend_env = backend_dir / ".env"
    frontend_env = frontend_dir / ".env.local"

    required_paths = [
        (backend_dir / ".venv", "backend/.venv"),
        (backend_env, "backend/.env"),
        (frontend_env, "frontend/.env.local"),
        (frontend_dir / "node_modules", "frontend/node_modules"),
    ]

    missing = [label for p, label in required_paths if not p.exists()]
    if missing:
        print("\n✖ Project has not been set up.")
        print("Please run:")
        print("  python scripts/setup.py\n")
        print("Missing:")
        for m in missing:
            print(f"  - {m}")
        raise SystemExit(1)

    # STEP 2 — Determine extraction mode from backend/.env (GEMINI_API_KEY presence).
    env_data = _parse_env_file(backend_env)
    gemini_key = env_data.get("GEMINI_API_KEY", "").strip()
    mode = "Gemini AI" if gemini_key else "Mock Mode"
    print(f"\nExtraction Mode: {mode}\n")

    backend_health_url = "http://127.0.0.1:8000/api/v1/health"
    frontend_url = "http://localhost:3000"

    backend_proc: Optional[ProcHandle] = None
    frontend_proc: Optional[ProcHandle] = None

    try:
        # STEP 3 — Start backend (reuse if already running).
        if not backend_venv_python.exists():
            raise RuntimeError(f"Backend venv python not found: {backend_venv_python}")
        if _port_in_use(backend_health_url):
            print("✓ Backend already running (health endpoint responds). Reusing it.")
        else:
            print("Starting backend...")
            backend_cmd = [
                str(backend_venv_python),
                "-m",
                "uvicorn",
                "app.main:app",
                "--reload",
            ]
            backend_proc = _start_proc(
                "backend",
                backend_cmd,
                cwd=backend_dir,
            )

        # STEP 4 — Wait until backend is ready.
        print("Waiting for backend readiness...")
        _wait_http(backend_health_url, timeout_s=60, interval_s=1.0)
        print("✓ Backend is ready")

        # STEP 5 — Start frontend (reuse if already running).
        # On some Windows setups npm can be missing from PATH even when Node is installed.
        # We attempt to locate it and fail with a clear message.
        _require_executable("npm", label="npm")
        if _port_in_use(frontend_url):
            print("✓ Frontend already running. Reusing it.")
        else:
            print("Starting frontend...")
            frontend_cmd = ["npm", "run", "dev"]
            frontend_proc = _start_proc(
                "frontend",
                frontend_cmd,
                cwd=frontend_dir,
            )

        # STEP 6 — Wait until frontend is ready.
        print("Waiting for frontend readiness...")
        _wait_http(frontend_url, timeout_s=60, interval_s=1.0)
        print("✓ Frontend is ready")

        # STEP 8 — Display runtime summary.
        backend_base = "http://127.0.0.1:8000"
        swagger_url = f"{backend_base}/docs"

        print("\n" + "=" * 58)
        print("Application Running Successfully")
        print("=" * 58)
        print(f"\nFrontend     : {frontend_url}")
        print(f"Backend API  : {backend_base}")
        print(f"Swagger      : {swagger_url}")
        print(f"Health Check : {backend_health_url}")
        print(f"Extraction Mode: {mode}\n")
        print("Press CTRL+C to stop the application.\n")

        # STEP 7 — Open browser.
        try:
            webbrowser.open(frontend_url)
            print("✓ Browser opened")
        except Exception:
            print("⚠ Could not open browser automatically.")
            print(f"  Open manually: {frontend_url}")

        # Keep running until user interrupts (or child exits unexpectedly).
        while True:
            time.sleep(0.5)
            if backend_proc and backend_proc.popen.poll() is not None:
                raise RuntimeError("Backend process exited unexpectedly.")
            if frontend_proc and frontend_proc.popen.poll() is not None:
                raise RuntimeError("Frontend process exited unexpectedly.")

    except KeyboardInterrupt:
        print("\nCTRL+C received. Stopping services...")
    except Exception as exc:
        print(f"\n✖ Launcher error: {exc}")
        raise SystemExit(1)
    finally:
        # SHUTDOWN BEHAVIOUR: gracefully stop backend and frontend in reverse order.
        if frontend_proc:
            _terminate_proc(frontend_proc)
        if backend_proc:
            _terminate_proc(backend_proc)

        print("Shutdown complete.")

if __name__ == "__main__":
    main()