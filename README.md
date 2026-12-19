# new-moneykeeper

Personal-finance app rebuild on the **SDLC Python + FastAPI** process kit.

## Layout

| Path | Description |
|------|-------------|
| `templates/app/` | Active FastAPI application skeleton (dev/stand) |
| `legacy/` | Original Flask Moneykeeper — reference only |
| `.cursor/` | Cursor agents, skills, rules, install/preflight |
| `docs/` | Pipeline, gates, architecture; [структура проекта](docs/project-structure.md) |
| `scripts/` | Kit validation and CI helpers |
| `project-profile.yaml` | Stack profile (postgres, alembic, compose, llm off) |

## Quick start

```bash
bash .cursor/scripts/install.sh
bash .cursor/scripts/preflight.sh
cp templates/app/.env.example templates/app/.env   # local only; never commit
cd templates/app && uv sync && bash scripts/check.sh
```

Compose (postgres) is documented in [docs/kit/container-runtime.md](docs/kit/container-runtime.md).

## Process

Agents follow [docs/process/pipeline.md](docs/process/pipeline.md). Cloud rules: [AGENTS.md](AGENTS.md).

Kit source: [vgurov-dev/sdlc-python-fastapi](https://github.com/vgurov-dev/sdlc-python-fastapi). Legacy reference: [vgurov-dev/moneykeeper](https://github.com/vgurov-dev/moneykeeper).
