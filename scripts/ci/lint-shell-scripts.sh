#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

if command -v shellcheck >/dev/null 2>&1; then
  mapfile -t FILES < <(find .cursor/scripts scripts -name '*.sh' -type f 2>/dev/null | sort)
  shellcheck "${FILES[@]}"
  echo "lint-shell-scripts: ok (shellcheck)"
else
  echo "lint-shell-scripts: SKIP shellcheck not installed"
fi
