#!/usr/bin/env python3
"""
Traffix – Quick Start Script
Runs database init, seeding, and starts both the API and Dashboard.
"""
import subprocess
import sys
import os
import time

ROOT = os.path.dirname(os.path.abspath(__file__))


def run(cmd, **kwargs):
    print(f"\n{'='*60}")
    print(f">  {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    print(f"{'='*60}")
    result = subprocess.run(cmd, **kwargs, cwd=ROOT)
    if result.returncode != 0:
        print(f"ERROR: Command failed with exit code {result.returncode}")
        sys.exit(result.returncode)
    return result


if __name__ == "__main__":
    print("""
============================================================
                  TRAFFIX - Quick Start
        AI-Powered Smart Traffic Safety System
============================================================
    """)

    print("Step 1: Initialising database and seeding data...")
    run([sys.executable, "-m", "data.seed_data"], shell=False)

    print("\nDatabase ready.")
    print("\nStep 2: Starting services...")
    print("  API       -> http://localhost:8000")
    print("  API Docs  -> http://localhost:8000/docs")
    print("  Dashboard -> http://localhost:8501")
    print("\n Press Ctrl+C to stop.\n")

    api = subprocess.Popen([
        sys.executable, "-m", "uvicorn",
        "backend.app.main:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload",
    ], cwd=ROOT)

    time.sleep(2)

    dashboard = subprocess.Popen([
        sys.executable, "-m", "streamlit", "run",
        "frontend/app.py",
        "--server.port", "8501",
        "--server.address", "0.0.0.0",
        "--theme.base", "dark",
        "--theme.primaryColor", "#3b82f6",
        "--theme.backgroundColor", "#0a0d14",
        "--theme.secondaryBackgroundColor", "#111827",
        "--theme.textColor", "#f1f5f9",
    ], cwd=ROOT)

    try:
        api.wait()
        dashboard.wait()
    except KeyboardInterrupt:
        print("\n\nShutting down Traffix...")
        api.terminate()
        dashboard.terminate()
        print("Stopped cleanly.")
