#!/usr/bin/env python3
"""scripts/setup.py

Cross-platform project setup automation.

Goal: prepare the project for first use with:

  python scripts/setup.py

This script installs:
- Backend: creates backend/.venv (if missing), upgrades pip, and installs backend/requirements.txt
- Frontend: runs npm install in frontend/

It also creates environment files if missing:
- backend/.env from backend/.env.example
- frontend/.env.local from frontend/.env.example

The script NEVER modifies application logic or runtime behavior.
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional


MIN_PYTHON = (3, 11)
BACKEND_DIRNAME = "backend"
FRONTEND_DIRNAME = "frontend"


def _print_banner() -> None:
    print("=" * 58)
    print("Isometric Drawing → Automated MTO Generator")
    print("Project Setup")
    print("=" * 58)


def _find_repo_root() -> Path:
    """Auto-detect repository root.

    This file lives at <root>/scripts/setup.py, so root is the parent of scripts/.
    """
    scripts_dir = Path(__file__).resolve().parent
    root = scripts_dir.parent
    if not (root / BACKEND_DIRNAME).is_dir() or not (root / FRONTEND_DIRNAME).is_dir():
        raise RuntimeError(f"Could not locate repository root from scripts dir: {scripts_dir}")
    return root


def _check_python() -> None:
    v = sys.version_info
    if (v.major, v.minor) < MIN_PYTHON:
        print("\n✖ Python 3.11 or newer is required.")
        print("Download: https://python.org/downloads\n")
        raise SystemExit(1)
    print(f"✓ Python detected: {platform.python_version()}")


def _which(cmd: str) -> Optional[str]:
    return shutil.which(cmd)


def _run(cmd: list[str], *, cwd: Path) -> None:
    print(f"\n→ Running: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(cwd), check=True)


def _run_quiet(cmd: list[str]) -> str:
    out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True)
    return out.strip()


def _check_node_and_npm() -> None:
    node_path = _which("node")
    if not node_path:
        print("\n✖ node is missing from PATH.")
        print("Install Node.js from: https://nodejs.org/en/download\n")
        raise SystemExit(1)

    npm_path = _which("npm")
    if not npm_path:
        print("\n✖ npm is missing from PATH.")
        print("Install Node.js (includes npm) from: https://nodejs.org/en/download\n")
        raise SystemExit(1)

    node_version = _run_quiet(["node", "-v"])  # e.g. v20.11.1
    major = 0
    try:
        major = int(node_version.lstrip("v").split(".")[0])
    except Exception:
        major = 0

    if major < 20:
        print(f"\n✖ Node.js {node_version} detected. Minimum supported is 20+.")
        print("Install/upgrade Node.js from: https://nodejs.org/en/download\n")
        raise SystemExit(1)

    # Windows quirk: prefer npm.cmd for reliable execution.
    if platform.system().lower().startswith("win"):
        npm_version = _run_quiet(["npm.cmd", "-v"])
    else:
        npm_version = _run_quiet(["npm", "-v"])
    print(f"✓ Node.js detected: {node_version}")
    print(f"✓ npm detected: {npm_version}")


def _venv_python(backend_dir: Path, venv_dir: Path) -> Path:
    if platform.system().lower().startswith("win"):
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _copy_if_missing(src: Path, dst: Path, label: str) -> None:
    if dst.exists():
        print(f"✓ {label} already exists")
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)
    print(f"✓ {label} created")


def _validate_installation(repo_root: Path) -> None:
    backend_dir = repo_root / BACKEND_DIRNAME
    frontend_dir = repo_root / FRONTEND_DIRNAME

    checks: list[tuple[str, bool]] = [
        ("backend/.venv", (backend_dir / ".venv").exists()),
        ("backend/.env", (backend_dir / ".env").exists()),
        ("frontend/.env.local", (frontend_dir / ".env.local").exists()),
        ("frontend/node_modules", (frontend_dir / "node_modules").exists()),
    ]

    ok = True
    width = max(len(name) for name, _ in checks)

    print("\nInstallation summary")
    print("-" * (width + 30))
    for name, passed in checks:
        ok = ok and passed
        mark = "✓" if passed else "✖"
        print(f"{mark} {name.ljust(width)} : {'OK' if passed else 'Missing'}")
    print("-" * (width + 30))

    if not ok:
        raise SystemExit(1)


def main() -> None:
    try:
        _print_banner()
        repo_root = _find_repo_root()
        backend_dir = repo_root / BACKEND_DIRNAME
        frontend_dir = repo_root / FRONTEND_DIRNAME

        print("\n[1/13] Verify Python")
        _check_python()

        print("\n[2/13] Verify Node.js")
        _check_node_and_npm()

        if not (backend_dir / "requirements.txt").is_file():
            print(f"\n✖ Missing: {backend_dir / 'requirements.txt'}")
            raise SystemExit(1)

        # Step 5: Create Backend Virtual Environment
        print("\n[3/13] Create Backend Virtual Environment")
        venv_dir = backend_dir / ".venv"
        if venv_dir.exists():
            print("✓ Existing virtual environment detected.")
        else:
            print("→ Creating backend virtual environment at backend/.venv")
            _run([sys.executable, "-m", "venv", str(venv_dir)], cwd=repo_root)
            print("✓ Backend virtual environment created")

        # Step 6: Locate Virtual Environment Python
        print("\n[4/13] Locate virtual environment Python")
        venv_python = _venv_python(backend_dir, venv_dir)
        if not venv_python.exists():
            print("\n✖ Could not locate virtual environment Python.")
            raise SystemExit(1)
        print(f"✓ Using venv python: {venv_python}")

        # Step 7: Upgrade pip
        print("\n[5/13] Upgrade pip")
        _run([str(venv_python), "-m", "pip", "install", "--upgrade", "pip"], cwd=repo_root)

        # Step 8: Install Backend Dependencies
        print("\n[6/13] Install backend dependencies")
        _run(
            [str(venv_python), "-m", "pip", "install", "-r", str(backend_dir / "requirements.txt")],
            cwd=repo_root,
        )

        # Step 9: Install Frontend Dependencies
        print("\n[7/13] Install frontend dependencies")
        if platform.system().lower().startswith("win"):
            _run(["npm.cmd", "install"], cwd=frontend_dir)
        else:
            _run(["npm", "install"], cwd=frontend_dir)

        # Step 10: Create backend/.env if missing
        print("\n[8/13] Create backend environment file")
        _copy_if_missing(backend_dir / ".env.example", backend_dir / ".env", label="backend/.env")

        # Step 11: Create frontend/.env.local if missing
        print("\n[9/13] Create frontend environment file")
        _copy_if_missing(frontend_dir / ".env.example", frontend_dir / ".env.local", label="frontend/.env.local")

        # Step 12: Validate Installation
        print("\n[10/13] Validate installation")
        _validate_installation(repo_root)

        # Step 13: Completion message
        print("\n" + "=" * 58)
        print("Setup completed successfully!")
        print("=" * 58)

        print("\nNext Steps\n")
        print("1. (Optional) Open backend/.env")
        print("   Find GEMINI_API_KEY=")
        print("   Paste your Google AI Studio API key.")
        print("   If left empty, the application automatically runs in Mock Mode.\n")

        print("2. Run:")
        print("   python scripts/launcher.py\n")

    except KeyboardInterrupt:
        print("\nInterrupted by user.")
        raise SystemExit(130)
    except subprocess.CalledProcessError as e:
        print(f"\n✖ Setup failed during command execution (exit code {e.returncode}).")
        print("No further steps were completed.")
        raise SystemExit(e.returncode)
    except Exception as e:
        print(f"\n✖ Setup failed: {e}")
        print("Please fix the issue and re-run: python scripts/setup.py")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
