#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONPATH="$ROOT"
if [[ -f "${ROOT}/.venv/bin/activate" ]]; then
  # shellcheck disable=SC1091
  source "${ROOT}/.venv/bin/activate"
fi

run() {
  echo "+ $*"
  "$@"
}

skip() {
  echo "SKIP: $*"
}

require() {
  if ! command -v "$1" >/dev/null 2>&1; then
    skip "$1 not installed"
    return 1
  fi
  return 0
}

COV_MIN="${COVERAGE_MIN:-80}"

if require uv; then
  run uv lock --check
fi

if require ruff; then
  run ruff check app tests
  run ruff format --check app tests
else
  skip "ruff"
fi

if require pyright; then
  run pyright app
else
  skip "pyright"
fi

if require lint-imports; then
  run lint-imports
else
  skip "lint-imports"
fi

if require deptry; then
  run deptry .
else
  skip "deptry"
fi

if require pytest; then
  run pytest -n auto --cov=app --cov-report=term-missing --cov-fail-under="$COV_MIN"
else
  skip "pytest"
fi

if require alembic; then
  export DATABASE_URL="${DATABASE_URL:-sqlite+aiosqlite:///./.check.db}"
  rm -f .check.db
  run alembic upgrade head
  run alembic check
  if [[ -f "${ROOT}/../../scripts/ci/check-alembic-heads.py" ]]; then
    run python3 "${ROOT}/../../scripts/ci/check-alembic-heads.py" "$ROOT"
  else
  run alembic heads | wc -l | grep -qx 1
  fi
else
  skip "alembic"
fi

SNAP="${ROOT}/../../scripts/ci/openapi-snapshot.py"
if [[ -f "$SNAP" ]] && require python3; then
  run python3 "$SNAP" --check --app-root "$ROOT"
else
  skip "openapi-snapshot"
fi

OAS_BASE="${OASDIFF_BASE_REF:-origin/main}"
OAS_SNAP="${ROOT}/docs/api/openapi.json"
REPO_ROOT="$(cd "${ROOT}/../.." && pwd)"
GIT_OAS_PATH="templates/app/docs/api/openapi.json"
if command -v oasdiff >/dev/null 2>&1 && [[ -f "$OAS_SNAP" ]]; then
  OAS_TMP="$(mktemp)"
  if git -C "$REPO_ROOT" show "${OAS_BASE}:${GIT_OAS_PATH}" >"$OAS_TMP" 2>/dev/null; then
    if oasdiff breaking "$OAS_TMP" "$OAS_SNAP"; then
      echo "oasdiff breaking: ok"
    else
      rm -f "$OAS_TMP"
      echo "oasdiff breaking: FAIL (set breaking: true in delta.yaml if intentional)" >&2
      exit 1
    fi
    rm -f "$OAS_TMP"
  else
    rm -f "$OAS_TMP"
    skip "oasdiff base openapi not found on ${OAS_BASE}"
  fi
else
  skip "oasdiff not installed or missing ${OAS_SNAP}"
fi

if require pip-audit; then
  run pip-audit
else
  skip "pip-audit"
fi

if require gitleaks; then
  run gitleaks detect --source . --no-git -v
else
  skip "gitleaks"
fi

echo "templates/app check.sh: done"
