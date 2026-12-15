# Container runtime (template app)

`templates/app/` ships a dev/stand container setup: `Dockerfile`, `compose.yaml`, `.dockerignore` and `docker/entrypoint.sh`. Primary agent: **infra-author**. Targets **dev** and **stand** only; `ENV_KIND` stays `dev` in compose.

## Image

| Aspect | Behavior |
|--------|----------|
| Base images | `ghcr.io/astral-sh/uv:python3.12-bookworm-slim` (builder), `python:3.12-slim-bookworm` (runtime), pinned to the minor version |
| Dependencies | Two-step `uv sync --frozen --no-dev`: first `--no-install-project` (cached while `uv.lock` is unchanged), then the project; both use `--mount=type=cache` |
| User | Non-root, numeric uid `10001` |
| Build context | `.dockerignore` excludes `.git`, virtualenvs, caches, `*.db`, `data/`, every `.env*` file (including `.env.example`), `tests/`, `evals/`, `docs/`, `scripts/` |
| Data directory | `/app/data` is created and owned by the runtime user so a named volume mounted there is writable |

## Health

| Endpoint | Meaning | Used by |
|----------|---------|---------|
| `/health` | Process is serving; no database access | Dockerfile `HEALTHCHECK`, compose `healthcheck` |
| `/ready` | Database session works | Orchestrator readiness gates and dependent services |

The probe is a `python -c` call to `urllib.request.urlopen`; the runtime image has no `curl`, and no extra packages are installed. A non-2xx answer or a connection error makes the probe exit non-zero.

## Startup and migrations

`docker/entrypoint.sh` runs before the server command:

| Variable | Default (image) | Default (compose) | Effect |
|----------|-----------------|-------------------|--------|
| `RUN_MIGRATIONS` | `0` | `1` | `1` runs `alembic upgrade head` before uvicorn; skipped with a warning when `alembic.ini` or the `alembic` binary is absent (profile `db.orm: none`) |
| `WEB_CONCURRENCY` | `1` | `1` (override from the shell) | Number of uvicorn workers |

Run migrations from a single replica: parallel replicas racing on `upgrade head` are not guarded. For `orm: none` with yoyo, replace the entrypoint block with the yoyo apply command.

## Compose

- Service `api` publishes port `8000`.
- SQLite lives on the named volume `api-data` mounted at `/app/data`; no host bind mount, so file ownership never depends on the host user.
- `docker compose down -v` removes the volume and with it the dev database.

See also [migration-safety.md](migration-safety.md) and [quality-gates.md](quality-gates.md).
