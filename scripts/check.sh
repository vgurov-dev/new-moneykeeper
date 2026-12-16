#!/usr/bin/env bash
# Kit repository aggregate check (application T0 lives in templates/app).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "== validate-process-kit =="
python3 scripts/ci/validate-process-kit.py --run-self-tests
python3 scripts/ci/validate-process-kit.py

echo "== model routing =="
python3 scripts/ci/check-model-routing.py

echo "== ci unit tests =="
python3 -m unittest discover -s scripts/ci/tests -p 'test_*.py'

echo "== token baseline =="
python3 scripts/ci/token-baseline.py --check --strict

echo "== shell scripts =="
bash scripts/ci/lint-shell-scripts.sh

if [[ -d templates/app ]]; then
  echo "== templates/app check =="
  (cd templates/app && bash scripts/check.sh)
fi

echo "check.sh: all kit checks passed"
