#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

PY="${PYTHON_VERSION:-3.12}"
if command -v uv >/dev/null 2>&1; then
  :
elif command -v python3 >/dev/null 2>&1; then
  python3 -m pip install --user uv 2>/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="${HOME}/.local/bin:${PATH}"
else
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="${HOME}/.local/bin:${PATH}"
fi

uv python install "$PY" 2>/dev/null || true

if [[ -f "${ROOT}/templates/app/pyproject.toml" ]]; then
  (
    cd "${ROOT}/templates/app"
    if ! uv sync --frozen 2>/dev/null; then
      uv sync
    fi
  )
fi

if [[ -f "${ROOT}/pyproject.toml" ]]; then
  if ! uv sync --frozen 2>/dev/null; then
    uv sync
  fi
fi

install_optional() {
  local label="$1"
  shift
  if "$@"; then
    echo "install.sh: optional ${label} installed"
    return 0
  fi
  echo "install.sh: optional ${label} not installed (best-effort; some check.sh steps may SKIP)"
  return 0
}

if command -v apt-get >/dev/null 2>&1; then
  install_optional shellcheck bash -c "sudo apt-get update -qq && sudo apt-get install -y -qq shellcheck"
else
  install_optional shellcheck command -v shellcheck
fi

if command -v gitleaks >/dev/null 2>&1; then
  echo "install.sh: optional gitleaks already present"
elif command -v brew >/dev/null 2>&1; then
  install_optional gitleaks brew install gitleaks
else
  GL_VERSION="${GITLEAKS_VERSION:-8.24.2}"
  GL_URL="https://github.com/gitleaks/gitleaks/releases/download/v${GL_VERSION}/gitleaks_${GL_VERSION}_linux_x64.tar.gz"
  install_optional gitleaks bash -c "curl -fsSL \"${GL_URL}\" | tar -xz -C /tmp && install -m 0755 /tmp/gitleaks \"${HOME}/.local/bin/gitleaks\""
  export PATH="${HOME}/.local/bin:${PATH}"
fi

echo "install.sh: toolchain ready (Python ${PY}, uv)."
