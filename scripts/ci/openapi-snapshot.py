#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


def generate_schema(app_root: Path) -> dict:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(app_root)
    code = """
import json
from app.main import create_app
app = create_app()
print(json.dumps(app.openapi(), indent=2, sort_keys=True))
"""
    out = subprocess.check_output(
        [sys.executable, "-c", code],
        cwd=app_root,
        env=env,
        text=True,
    )
    return json.loads(out)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--app-root", default=".")
    args = parser.parse_args()
    app_root = Path(args.app_root).resolve()
    out_path = app_root / "docs/api/openapi.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    schema = generate_schema(app_root)
    new_text = json.dumps(schema, indent=2, sort_keys=True) + "\n"

    if args.write or not out_path.exists():
        out_path.write_text(new_text, encoding="utf-8")
        print(f"openapi-snapshot: wrote {out_path}")
        return 0

    if args.check:
        old = out_path.read_text(encoding="utf-8")
        if old != new_text:
            print("openapi-snapshot: drift detected (run with --write)", file=sys.stderr)
            return 1
        print("openapi-snapshot: ok")
        return 0

    print("openapi-snapshot: specify --check or --write")
    return 2


if __name__ == "__main__":
    sys.exit(main())
