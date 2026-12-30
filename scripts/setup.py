"""Cross-platform setup script for NeuroVoice (Windows, Linux, macOS)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend" / "neurovoice_flutter"
VENV = BACKEND / ".venv"


def venv_python() -> Path:
    if os.name == "nt":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def run(cmd: list[str], cwd: Path) -> None:
    print(f"\n> ({cwd.name}) {' '.join(cmd)}")
    subprocess.check_call(cmd, cwd=str(cwd))


def main() -> None:
    print("=== NeuroVoice Setup ===")
    if not VENV.exists():
        run([sys.executable, "-m", "venv", str(VENV)], cwd=BACKEND)

    py = str(venv_python())
    run([py, "-m", "pip", "install", "--upgrade", "pip"], cwd=BACKEND)
    run([py, "-m", "pip", "install", "-r", "requirements.txt"], cwd=BACKEND)

    env_file = BACKEND / ".env"
    env_example = BACKEND / ".env.example"
    if not env_file.exists() and env_example.exists():
        shutil.copy2(env_example, env_file)
        print("Created backend/.env from .env.example (update secrets for production).")

    model_file = ROOT / "models" / "demo_rf_model.joblib"
    if not model_file.exists():
        run([py, "-m", "ml.train_model", "--regenerate"], cwd=BACKEND)
    else:
        print(f"Demo model already present: {model_file}")

    run([py, "init_db.py", "--seed-demo"], cwd=BACKEND)

    if shutil.which("flutter"):
        run(["flutter", "pub", "get"], cwd=FRONTEND)
    else:
        print("Flutter SDK not found on PATH; skipping 'flutter pub get'.")

    print("\nSetup complete! Start dev servers with: python scripts/run_dev.py")


if __name__ == "__main__":
    main()
