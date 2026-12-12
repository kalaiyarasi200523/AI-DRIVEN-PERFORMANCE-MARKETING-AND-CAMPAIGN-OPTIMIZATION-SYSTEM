"""Root-level VS Code launcher for MarketMind AI (backend + frontend)."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"


def bootstrap_data_and_models() -> None:
    """Ensure SQLite database, 90-day synthetic dataset, and ML models exist."""
    sys.path.insert(0, str(BACKEND_DIR))
    from app.services.ingestion import ensure_seed_data
    from app.ml.conversion_predictor import get_conversion_evaluation

    ensure_seed_data()
    get_conversion_evaluation()


def main() -> int:
    print("============================================================")
    print("  MarketMind AI - Performance Marketing Optimization Suite  ")
    print("============================================================")
    print(f"Project Root : {ROOT_DIR}")

    print("[1/3] Initializing SQLite database, 90-day synthetic data, and ML models...")
    bootstrap_data_and_models()

    backend_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
        "--reload",
    ]
    print("[2/3] Starting FastAPI backend on http://127.0.0.1:8000 ...")
    backend_proc = subprocess.Popen(backend_cmd, cwd=str(BACKEND_DIR))

    npm_exec = shutil.which("npm") or shutil.which("npm.cmd")
    frontend_proc = None
    if npm_exec and (FRONTEND_DIR / "package.json").exists():
        if not (FRONTEND_DIR / "node_modules").exists():
            print("[2.5/3] Installing frontend dependencies (npm install)...")
            subprocess.run([npm_exec, "install"], cwd=str(FRONTEND_DIR), check=True)
        print("[3/3] Starting React + Vite frontend on http://127.0.0.1:5173 ...")
        frontend_proc = subprocess.Popen(
            [npm_exec, "run", "dev"],
            cwd=str(FRONTEND_DIR),
        )
    else:
        print("[!] Node.js / npm not found in PATH. Backend API is running at http://127.0.0.1:8000/docs")
        print("    Install Node.js LTS and run 'npm install && npm run dev' inside frontend/ to start the UI.")

    processes = [p for p in (backend_proc, frontend_proc) if p is not None]
    print("\nPress Ctrl+C to stop all MarketMind AI servers.\n")

    def shutdown(*_args):
        print("\nShutting down MarketMind AI servers...")
        for proc in processes:
            if proc.poll() is None:
                proc.terminate()
        for proc in processes:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, shutdown)

    try:
        while True:
            for proc in processes:
                code = proc.poll()
                if code is not None:
                    print(f"Process exited with code {code}. Stopping remaining processes...")
                    shutdown()
            time.sleep(1)
    except KeyboardInterrupt:
        shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
