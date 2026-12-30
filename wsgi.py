"""WSGI entry point for Gunicorn / Cloud Run serving Flask API + Flutter Web bundle."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# Cloud Run's slim python313 --no-build base image omits libsqlite3.so.0.
# Fall back to the statically linked pysqlite3-binary wheel vendored in ./vendor.
try:
    import sqlite3  # noqa: F401
except ImportError:
    import pysqlite3
    import pysqlite3.dbapi2

    sys.modules["sqlite3"] = pysqlite3
    sys.modules["sqlite3.dbapi2"] = pysqlite3.dbapi2

REPO_ROOT = Path(__file__).resolve().parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import create_app  # noqa: E402

seed_on_start = os.getenv("SEED_DEMO_ACCOUNTS", "1").strip().lower() in ("1", "true", "yes")
app = create_app(seed_demo=seed_on_start)
