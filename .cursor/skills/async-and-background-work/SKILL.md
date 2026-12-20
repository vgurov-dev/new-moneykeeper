---
name: async-and-background-work
description: "Use when adding sync I/O in async routes, FastAPI BackgroundTasks, or durable workers (arq/Huey); triggers include blocking calls, outbox tables, post-response side effects, project-profile workers.kind."
---

# async-and-background-work

## When to use

Any `async def` route or service that calls blocking libraries, sends email, or enqueues durable work. Read `workers.kind` in `project-profile.yaml`.

## Rules

- **MUST NOT** call blocking I/O directly inside `async def` (filesystem, sync DB drivers, CPU-heavy work).
- **MUST** wrap sync libraries with `starlette.concurrency.run_in_threadpool`.
- **MAY** use FastAPI `BackgroundTasks` only for **best-effort** work after the response (metrics, fire-and-forget cache refresh).
- **MUST** use **arq** (Postgres + Redis) or **Huey** / SqliteHuey when work must survive process crash (`workers.kind`).
- **MUST** implement outbox pattern for critical side effects: insert outbox row in same DB transaction as domain change; worker polls outbox.
- **MUST NOT** pass open `AsyncSession` into background tasks; open a new session in the worker.

## Threadpool offload

```python
from starlette.concurrency import run_in_threadpool

async def parse_upload(file: UploadFile) -> dict:
    data = await file.read()
    return await run_in_threadpool(parse_bytes_sync, data)
```

## BackgroundTasks (best-effort)

```python
@router.post("/items")
async def create_item(
    background: BackgroundTasks,
    svc: ItemService = Depends(get_item_service),
):
    item = await svc.create(...)
    background.add_task(svc.notify_search_index, item.id)  # ok if loss acceptable
    return item
```

## Durable enqueue (sketch)

```python
async def create_order(self, ...):
    async with self._session.begin():
        order = Order(...)
        self._session.add(order)
        self._session.add(Outbox(kind="order_created", payload={"id": str(order.id)}))
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| `time.sleep` in route | `asyncio.sleep` or worker |
| `BackgroundTasks` for payment capture | Outbox + arq/Huey |
| Long job in request thread | 202 + job id or worker |

## Code-gate checklist

- [ ] Profile `workers.kind` matches implementation
- [ ] Outbox or queue for must-not-lose events
- [ ] RAG reindex uses worker per **rag-pipeline**

## `check.sh` coverage

- **pytest** with fakes; no real broker required in T0
- **ruff** async rules (blocking calls flagged if configured)

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `workers.kind: none` | Only `BackgroundTasks` / threadpool |
| `workers.kind: arq` | Redis + worker process expected in compose |
| `workers.kind: huey` | Lighter queue; SqliteHuey for dev |
