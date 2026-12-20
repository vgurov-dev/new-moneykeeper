---
name: fastapi-backend-delivery
description: "Use when adding or changing FastAPI routers, module services, HTTP handlers, pagination, or API error responses; triggers include router.py, service.py, deps.py, RFC 9457, problem+json, cursor or keyset paging."
---

# fastapi-backend-delivery

## When to use

Apply while implementing or reviewing HTTP APIs in `app/modules/<name>/`: routers stay thin, services own behavior, and every failure maps to **RFC 9457** `application/problem+json` via `app.core.errors.Problem`.

## Rules

- **MUST** keep `router.py` limited to HTTP mapping, dependency injection, and `response_model` declarations.
- **MUST** inject collaborators through `deps.py` (`Depends(get_*_service)`), not construct services inside route bodies.
- **MUST** raise `Problem` (or domain exceptions translated in a module exception handler) instead of returning ad-hoc `JSONResponse` errors.
- **MUST** use Pydantic v2 output models in routes; see **pydantic-v2-contracts**.
- **MUST NOT** call repositories from routers; only services (and rarely shared core helpers).
- **MUST NOT** expose unbounded `limit` or offset pagination on large tables; prefer cursor or keyset.
- **MUST NOT** block the event loop inside `async def` routes; see **async-and-background-work**.

## Thin router pattern

```python
from fastapi import APIRouter, Depends, Query

from app.modules.example.deps import get_item_service
from app.modules.example.schemas import ItemOut, Page
from app.modules.example.service import ItemService

router = APIRouter(prefix="/items", tags=["items"])


@router.get("", response_model=Page[ItemOut])
async def list_items(
    svc: ItemService = Depends(get_item_service),
    cursor: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
) -> Page[ItemOut]:
    return await svc.list_page(cursor=cursor, limit=limit)
```

## RFC 9457 errors

```python
from app.core.errors import Problem

raise Problem(
    status=404,
    title="Item not found",
    detail=f"No item for id {item_id}",
    type_="https://example.com/problems/not-found",
)
```

Register `problem_handler` once on the app (`app/main.py`).

## Cursor pagination (default)

Encode `(sort_key, id)` in an opaque cursor; never use raw offsets for user-facing lists at scale.

```python
# service.py — keyset after (created_at, id)
stmt = (
    select(Item)
    .where(Item.tenant_id == tenant_id)
    .order_by(Item.created_at.desc(), Item.id.desc())
    .limit(limit + 1)
)
if cursor:
    created_at, item_id = decode_cursor(cursor)
    stmt = stmt.where(
        (Item.created_at < created_at)
        | ((Item.created_at == created_at) & (Item.id < item_id))
    )
```

Return `next_cursor` only when `limit + 1` rows were read.

## Anti-patterns

| Bad | Fix |
|-----|-----|
| `return await repo.get(...)` from router | Service method + `response_model` |
| `{ "error": "bad" }` with 400 | `Problem(status=400, title=...)` |
| `GET /items?offset=100000` on hot tables | Cursor/keyset via service |
| Business `if` branches in router | Move to `service.py` |

## Code-gate checklist

- [ ] No SQLAlchemy models or dicts returned from routes
- [ ] All 4xx/5xx paths produce problem+json
- [ ] List endpoints bounded (`limit` cap) and cursor/keyset documented in OpenAPI
- [ ] Cross-module calls go service→service only (**architecture-layers**)

## `check.sh` coverage

- **ruff** / **pyright** — typing and style on routers and services
- **pytest** — API tests via **pytest-async-testing**
- **openapi-snapshot** — contract reflects new query params and response schemas

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.enabled: false` | No LLM routes; standard HTTP modules only |
| `orm: none` | Services talk to repos backed by raw SQL or external clients; same router rules |
| `workers.*` | Side effects after response use workers per **async-and-background-work** |
