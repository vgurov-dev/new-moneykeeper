---
name: observability
description: "Use when adding logging, health checks, readiness probes, or request correlation; triggers include structlog, /health, /ready, request id middleware, OpenTelemetry mentions."
---

# observability

## When to use

`app/core/logging.py`, health routers, middleware in `main.py`, and worker jobs that need trace context.

## Rules

- **MUST** emit structured JSON logs (kit uses **structlog**) in non-local stand environments.
- **MUST** attach a **request id** per HTTP request; propagate to logs and outbound calls.
- **MUST** expose `GET /health` for liveness (process up) and `GET /ready` for readiness (DB ping).
- **MUST NOT** log secrets, full JWTs, or raw PII; see **fastapi-security-baseline** and **llm-safety-and-cost**.
- **SHOULD** integrate OpenTelemetry or Langfuse when `llm.tracing` / profile enables it.

## Request id middleware (sketch)

```python
import uuid
from starlette.middleware.base import BaseHTTPMiddleware

class RequestIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
        structlog.contextvars.bind_contextvars(request_id=request_id)
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        return response
```

## Readiness

```python
@router.get("/ready")
async def ready(session: AsyncSession = Depends(get_session)):
    await session.execute(text("SELECT 1"))
    return {"status": "ready"}
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| `print()` debugging in routes | structlog `log.info("item_created", id=...)` |
| `/health` hits DB and external APIs | Split liveness vs readiness |
| Same log config in tests | pytest caplog or log level override |

## Code-gate checklist

- [ ] New async boundaries log errors with request id
- [ ] Health endpoints documented for compose/k8s samples
- [ ] LLM usage logs include prompt version when enabled

## `check.sh` coverage

- **pytest** `test_health.py` smoke
- **ruff** on logging module

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.tracing: otel` | Export spans from LLM gateway |
| `workers.kind` | Workers use same log format + job id field |
