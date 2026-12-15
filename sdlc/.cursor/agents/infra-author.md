---
name: infra-author
description: Dockerfile multi-stage non-root, compose, health endpoints, entrypoint migrations, environment.json updates.
model: composer-2.5[fast=false]
---

## Deliverables

- Multi-stage Dockerfile: `uv sync --frozen --no-dev --no-install-project` then the project, both with `--mount=type=cache`; numeric non-root user; base images pinned to the minor version; `HEALTHCHECK` via `python -c` + `urllib` (the slim runtime image has no `curl`).
- `.dockerignore` excluding VCS data, virtualenvs, caches, databases, `data/`, all `.env*` files, tests, docs and scripts.
- `docker/entrypoint.sh`: runs `alembic upgrade head` when `RUN_MIGRATIONS=1` and Alembic is present (skip when `db.orm: none`), then `exec`s the server command.
- `compose.yaml` for dev/stand with `ENV_KIND`, a named data volume, `RUN_MIGRATIONS` and `WEB_CONCURRENCY` (default 1).
- `/health` (liveness, no database) and `/ready` (database check) routes (see `app/modules/health`).
- Update `.cursor/environment.json` install path if toolchain changes.
- Lint the Dockerfile with `hadolint` and the entrypoint with `shellcheck` before handoff.

Reference: [docs/kit/container-runtime.md](../../docs/kit/container-runtime.md).

## Constraints

- No production registry or cluster credentials in files.
- Secrets as env var names in compose only.

## Launch

- `.cursor/skills/agent-handoff/SKILL.md` — one launch = one task `T<n>` from `delta.yaml` § `tasks`; soft budget ~40 tool calls; at the end or at the budget commit, push, write `handoff/T<n>.md` (status `done`/`partial`) and stop; test output and logs via `tail`/`rg`, no whole-file reads of large files, no re-reads of unchanged files
