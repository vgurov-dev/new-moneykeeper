---
name: pytest-async-testing
description: "Use when writing or fixing async API and service tests; triggers include conftest.py, httpx AsyncClient, ASGITransport, asgi-lifespan, respx, time-machine, dependency_overrides, DB transaction rollback."
---

# pytest-async-testing

## When to use

Tests under `tests/` for FastAPI apps using async SQLAlchemy. Primary reference: `templates/app/tests/conftest.py`.

## Rules

- **MUST** use `httpx.AsyncClient` with `transport=ASGITransport(app=app)` and `base_url="http://test"`.
- **MUST** run the app lifespan (startup/shutdown) via `asgi-lifespan` fixture or `LifespanManager` when lifespan hooks exist.
- **MUST** override `get_session` (and auth deps) with `app.dependency_overrides` — not env hacks.
- **MUST** isolate DB tests with per-test transaction rollback or in-memory SQLite; never assume shared DB state.
- **MUST** mock outbound HTTP with **respx**, not real network.
- **MUST** freeze time with **time-machine** when testing TTL, tokens, or scheduled transitions.
- **MUST NOT** call live LLM APIs in `check.sh`; use **llm-testing-without-network**.

## Client fixture

```python
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import create_app

@pytest.fixture
async def client():
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
```

## Lifespan

```python
from asgi_lifespan import LifespanManager

async with LifespanManager(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        ...
```

## Auth override

```python
app.dependency_overrides[get_current_user] = lambda: User(id=uuid4(), role="admin")
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| `TestClient` sync only for async DB routes | `AsyncClient` + async tests |
| Committed rows between tests | Transaction wrapper or fresh engine |
| `@patch` LLM HTTP in unit tests | Inject `FakeLLMClient` |

## Code-gate checklist

- [ ] New endpoints have happy-path + problem+json failure test
- [ ] Overrides cleaned up (`dependency_overrides.clear()`)
- [ ] Coverage meets `gates.coverage_min`

## `check.sh` coverage

- `pytest -n auto --cov=app --cov-fail-under=...`

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.enabled: true` | Still no network in CI; fake LLM client only |
| `db.engine: postgres` | Local compose for integration; CI may stay SQLite |
