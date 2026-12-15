#!/bin/sh
# Container entrypoint: optional schema migration, then the server command.
set -eu

if [ "${RUN_MIGRATIONS:-0}" = "1" ]; then
  if [ -f alembic.ini ] && command -v alembic >/dev/null 2>&1; then
    echo "entrypoint: alembic upgrade head"
    alembic upgrade head
  else
    echo "entrypoint: RUN_MIGRATIONS=1 but alembic is not available, skipping" >&2
  fi
fi

exec "$@"
