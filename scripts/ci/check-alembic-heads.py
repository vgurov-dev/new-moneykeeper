#!/usr/bin/env python3
"""Ensure single Alembic head in app migrations."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def main() -> int:
    app_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    migrations = app_root / "alembic"
    if not migrations.is_dir():
        print("check-alembic-heads: SKIP (no alembic/)")
        return 0

    proc = subprocess.run(
        ["alembic", "heads"],
        cwd=app_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        print(proc.stderr or proc.stdout, file=sys.stderr)
        return proc.returncode
    lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip() and "(head)" in ln]
    if len(lines) != 1:
        print(f"check-alembic-heads: expected 1 head, got {len(lines)}", file=sys.stderr)
        print(proc.stdout, file=sys.stderr)
        return 1
    print("check-alembic-heads: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
