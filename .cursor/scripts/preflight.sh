#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

fail() {
  echo "preflight: ERROR: $*" >&2
  exit 1
}

command -v git >/dev/null 2>&1 || fail "git is required"
command -v python3 >/dev/null 2>&1 || fail "python3 is required"

if ! command -v uv >/dev/null 2>&1; then
  if [[ -x "${HOME}/.local/bin/uv" ]]; then
    export PATH="${HOME}/.local/bin:${PATH}"
  else
    fail "uv is required; run bash .cursor/scripts/install.sh"
  fi
fi

if [[ ! -f .env.example ]]; then
  fail "missing .env.example at repository root (or app root); copy from kit template"
fi

if [[ -f .env ]]; then
  echo "preflight: .env present"
else
  echo "preflight: WARN: no .env; using .env.example placeholders only for local dev"
fi

PROFILE="${PROJECT_PROFILE:-project-profile.yaml}"
if [[ -f "$PROFILE" ]]; then
  echo "preflight: profile ${PROFILE}"
else
  echo "preflight: WARN: no ${PROFILE}; using project-profile.example.yaml semantics"
fi

export ENV_KIND="${ENV_KIND:-dev}"
if [[ "$ENV_KIND" != "dev" && "$ENV_KIND" != "stand" ]]; then
  fail "ENV_KIND must be dev or stand (got: ${ENV_KIND})"
fi

echo "preflight: ENV_KIND=${ENV_KIND} ok"
echo "preflight: pass"
