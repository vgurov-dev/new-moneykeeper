#!/usr/bin/env bash
# Cursor hook: reads JSON from stdin; exit 2 to block.
set -euo pipefail
INPUT="$(cat)"
CMD="$(echo "$INPUT" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('command',''))" 2>/dev/null || true)"

block() {
  printf 'kit-guard: %s\n' "$*" >&2
  exit 2
}

if [[ "$CMD" == *"--no-verify"* ]]; then
  block "git commit --no-verify is forbidden"
fi

if [[ "$CMD" =~ git[[:space:]]+push[[:space:]]+origin[[:space:]]+main ]] || \
   [[ "$CMD" =~ git[[:space:]]+push[[:space:]]+.*[[:space:]]+main: ]] || \
   [[ "$CMD" == *"push origin main"* ]]; then
  block "direct push to main is forbidden; use a feature branch and PR"
fi

LOWER="$(echo "$CMD" | tr '[:upper:]' '[:lower:]')"
if [[ "$LOWER" == *"kubectl"*"prod"* ]] || [[ "$LOWER" == *"production"* && "$LOWER" == *"deploy"* ]]; then
  block "production deploy commands are forbidden (env_kind=dev|stand only)"
fi

exit 0
