"""Cross-platform development runner starting the NeuroVoice Flask API backend."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"


def venv_python() -> str:
    candidate = (
        BACKEND / ".venv" / "Scripts" / "python.exe"
        if os.name == "nt"
        else BACKEND / ".venv" / "bin" / "python"
    )
    return str(candidate) if candidate.exists() else sys.executable


def main() -> None:
    py = venv_python()
    print("=== Starting NeuroVoice Backend ===")
    print("API URL:  http://127.0.0.1:5000")
    print("Health:   http://127.0.0.1:5000/api/health")
    print("In a second terminal, launch Flutter:")
    print("  cd frontend/neurovoice_flutter && flutter run")
    print("Press Ctrl+C to stop.\n")

    proc = subprocess.Popen([py, "app.py"], cwd=str(BACKEND))
    try:
        proc.wait()
    except KeyboardInterrupt:
        print("\nStopping NeuroVoice backend...")
        proc.terminate()
        proc.wait(timeout=5)


if __name__ == "__main__":
    main()
