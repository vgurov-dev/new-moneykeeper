# Project profile schema

Copy `project-profile.example.yaml` to `project-profile.yaml` at the application repository root. Gates and skills read this file; CI scripts accept `PROJECT_PROFILE` to override the path.

## Fields

| Field | Type | Description |
|-------|------|-------------|
| `python` | string | CPython version (kit default `3.12`) |
| `package_manager` | enum | `uv` |
| `db.engine` | enum | `postgres` or `sqlite` |
| `db.orm` | enum | `sqlalchemy` or `none` |
| `migrations.tool` | enum | `alembic` when ORM is sqlalchemy; `yoyo` when `orm: none` |
| `workers.kind` | enum | `none`, `arq`, or `huey` |
| `runtime.mode` | enum | `native` or `compose` |
| `gates.coverage_min` | int | Minimum pytest coverage percent |
| `gates.pyright` | enum | `strict` for `app/` |
| `gates.openapi_snapshot` | bool | Enforce OpenAPI snapshot diff |
| `llm.enabled` | bool | When false, LLM skills and LLM code-gate checks are inactive |
| `llm.gateway` | enum | `litellm` or `openai-sdk` |
| `llm.vector_store` | enum | `none`, `pgvector`, or `qdrant` |
| `llm.tracing` | enum | `none`, `langfuse`, or `otel` |
| `llm.evals.enabled` | bool | Allow eval harness |
| `llm.evals.run_on` | enum | `manual` (default) |
| `llm.evals.budget_usd` | float | Spend cap per eval run |

## Gate behaviour

- **ORM sqlalchemy**: `alembic upgrade head`, `alembic check`, and `check-alembic-heads.py` run in T0.
- **ORM none**: Alembic steps are skipped; yoyo migration filenames must be unique (CI check).
- **LLM disabled**: Skills under LLM section in the manifest are not required; code-gate ignores LLM-specific checks.

## Validation

Example profile is valid YAML. Application repos should keep the profile committed and review changes in PR like any other contract.
