# Architecture layers

Vertical modules keep HTTP, business rules, and persistence separated. Core stays free of feature imports. Import-linter encodes allowed edges so violations fail T0.

## Vertical module layout

Each feature under `app/modules/<name>/` is a slice:

| File | Responsibility |
|------|------------------|
| `router.py` | HTTP mapping, `Depends`, `response_model` only |
| `schemas.py` | Pydantic API contracts (**pydantic-v2-contracts**) |
| `service.py` | Business logic, orchestration, `Problem` for domain errors |
| `repo.py` | SQL / external IO (**sqlalchemy-2-async-patterns**) |
| `models.py` | SQLAlchemy mappings when ORM enabled |
| `deps.py` | Wiring for FastAPI dependencies |

Routers **must not** import another module's `repo` or `models`. Cross-module work goes **service → service** (see contracts below).

## Core (`app/core/`)

Shared infrastructure only:

- `settings.py` — single `pydantic-settings` entry (**fastapi-security-baseline**)
- `db.py` — engine and session factory
- `errors.py` — RFC 9457 **problem+json**
- `logging.py`, `security.py`
- `llm/` — provider gateway when `llm.enabled` (**llm-gateway-and-structured-output**)

Core **must not** import `app.modules.*`.

## Import-linter contracts

The template ships `.importlinter` at the app root. Example contracts:

```ini
[importlinter]
root_package = app

[importlinter:contract:core-isolated]
name = Core isolated from modules
type = forbidden
source_modules =
    app.core
forbidden_modules =
    app.modules

[importlinter:contract:modules-no-repo-imports]
name = Modules do not import peer repos
type = forbidden
source_modules =
    app.modules
forbidden_modules =
    app.modules
ignore_imports =
    app.modules.*.service -> app.modules.*.service
```

Add `modules-no-repo-imports` when you are ready to enforce peer boundaries; until then the template enforces core isolation only. Changing contracts requires an ADR and architect review.

Run locally: `lint-imports` (via `scripts/check.sh`).

## Error and API surface

HTTP errors use `application/problem+json` (**fastapi-backend-delivery**). OpenAPI is the contract (**openapi-contract-gate**); list endpoints use cursor/keyset pagination.

## Background and integration

Durable work uses workers from `project-profile.yaml` (**async-and-background-work**). State-heavy domains use **domain-state-machine** in services.

## LLM layer

When `llm.enabled: true`, modules call `app/core/llm` only. Prompts live under `app/modules/<feature>/prompts/` (**prompt-management**). RAG and agents are separate modules with their own skills.

## Gates and skills map

| Concern | Skill / gate |
|---------|----------------|
| Layer boundaries | **python-quality-gates** (`lint-imports`) |
| HTTP delivery | **fastapi-backend-delivery** |
| Persistence | **sqlalchemy-2-async-patterns** |
| Migrations | **alembic-migration-safety** |
| Contracts | **openapi-contract-gate** |
| Tests | **pytest-async-testing** |

## `project-profile` effects

| Field | Layers impact |
|-------|-----------------|
| `db.orm: none` | Drop `models.py` ORM; repos use SQL; yoyo migrations |
| `llm.enabled: false` | Omit or stub `app/core/llm` routes |
| `workers.kind` | Outbox workers live outside request path; still no layer skips |

## Checklist for new modules

1. Create folder under `app/modules/<name>/` with all slice files.
2. Register router in `app/main.py`.
3. Extend import-linter if new cross-module edges are intentional.
4. Add tests with **pytest-async-testing** patterns.
5. Update OpenAPI snapshot when HTTP surface changes.
