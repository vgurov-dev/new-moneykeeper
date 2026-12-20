# API contracts

HTTP APIs are defined by FastAPI models and the generated OpenAPI document. Consumers and agents treat the snapshot as truth.

## Canonical OpenAPI

Path in the application tree: `docs/api/openapi.json`.

Regenerate after route or schema changes:

```bash
python3 scripts/ci/openapi-snapshot.py --write --app-root path/to/app
```

CI checks:

```bash
python3 scripts/ci/openapi-snapshot.py --check --app-root path/to/app
```

Optional breaking diff when `oasdiff` is installed (`templates/app/scripts/check.sh`):

```bash
oasdiff breaking path/to/base/openapi.json docs/api/openapi.json
```

## Errors (RFC 9457)

All application errors exposed to clients use `Content-Type: application/problem+json`.

Fields:

| Field | Required | Notes |
|-------|----------|-------|
| `type` | yes | URI or `about:blank` |
| `title` | yes | Short summary |
| `status` | yes | HTTP status |
| `detail` | no | Human-readable |
| extensions | no | Domain codes |

Implement via `app.core.errors.Problem` and a registered exception handler (**fastapi-backend-delivery**).

## Versioning and breaking changes

Breaking changes include: removing properties, tightening formats, renaming fields without alias, changing status codes for the same condition.

Process:

1. Set `openapi.breaking: true` in increment `delta.yaml` with justification.
2. Run `oasdiff breaking` when available; attach note in PR (**openapi-contract-gate**).
3. Describe consumer impact in PR (**change-integration**).

Non-breaking: additive fields, new optional query params, new endpoints.

## Pagination contracts

Prefer **cursor** or **keyset** list schemas. Shared types may live in module `schemas.py` or `app/core/schemas.py`.

Rules:

- `limit` with enforced maximum (e.g. 100)
- `next_cursor` opaque to clients
- Document sort order in OpenAPI description

Avoid large `offset` on hot collections.

## Request and response models

Pydantic v2 only (**pydantic-v2-contracts**):

- Input models: `strict=True` where coercion is dangerous
- Output models: never expose ORM directly
- Validation constraints appear in OpenAPI via `Field`

## Security-related contract notes

Document authentication scheme in OpenAPI (`Bearer`, API key header). CORS is runtime middleware — not always visible in OpenAPI; describe in module spec.

## Gates

| Step | Enforces |
|------|----------|
| `openapi-snapshot --check` | Snapshot matches code |
| `oasdiff breaking` | No silent breakages |
| code-gate | Semantic review of delta.yaml |

## Skills

- **fastapi-backend-delivery** — handlers and pagination
- **pydantic-v2-contracts** — models
- **openapi-contract-gate** — snapshot workflow
- **fastapi-security-baseline** — auth dependencies
