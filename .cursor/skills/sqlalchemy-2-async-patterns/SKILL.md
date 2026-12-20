---
name: sqlalchemy-2-async-patterns
description: "Use when writing or reviewing SQLAlchemy 2.x async sessions, repositories, relationships, or N+1 risks; triggers include models.py, repo.py, async_sessionmaker, selectinload, expire_on_commit, lazy=raise."
---

# sqlalchemy-2-async-patterns

## When to use

ORM code in `app/modules/<name>/models.py` and `repo.py`, plus `app/core/db.py` session factory. Skip when `project-profile.yaml` sets `db.orm: none` (use **alembic-migration-safety** yoyo path instead).

## Rules

- **MUST** use SQLAlchemy 2.0 style: `select()`, `session.execute()`, `session.scalar()`, mapped columns with `Mapped[]`.
- **MUST** set `expire_on_commit=False` on `async_sessionmaker` so instances remain usable after `commit()` inside services.
- **MUST** set `lazy="raise"` on relationships touched from API-facing code; eager-load explicitly in repos.
- **MUST** use `selectinload` / `joinedload` in the repository method that serves the API query — not in routers.
- **MUST** keep all SQL for a module inside that module's `repo.py`.
- **MUST NOT** use implicit IO in `@property` handlers that touch unloaded relations.
- **MUST NOT** share a single `AsyncSession` across concurrent tasks.

## Session factory

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)
```

## Repository with eager load

```python
from sqlalchemy import select
from sqlalchemy.orm import selectinload

class ItemRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_with_tags(self, item_id: UUID) -> Item | None:
        stmt = (
            select(Item)
            .where(Item.id == item_id)
            .options(selectinload(Item.tags))
        )
        return await self._session.scalar(stmt)
```

## Relationship defaults

```python
class Item(Base):
    tags: Mapped[list[Tag]] = relationship(
        back_populates="item",
        lazy="raise",
    )
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Access `item.tags` in router without load | Repo `options(selectinload(...))` |
| `expire_on_commit=True` then read attrs post-commit | `expire_on_commit=False` |
| `lazy="selectin"` hidden on model | `lazy="raise"` + explicit loads |
| Raw SQL in `service.py` | Move to `repo.py` |

## Code-gate checklist

- [ ] No `session.query()` legacy API
- [ ] Relationships used in API paths are eager-loaded in repo methods
- [ ] Commits happen in service layer; repos flush/add only
- [ ] Import-linter: modules do not import each other's `models` directly

## `check.sh` coverage

- **pyright** on `app/modules/**/repo.py` and `models.py`
- **pytest** with in-memory SQLite + transaction strategy (**pytest-async-testing**)
- **alembic upgrade head** when models change

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `db.orm: none` | Skill not applied; use yoyo SQL migrations |
| `db.engine: sqlite` | Tests often use `sqlite+aiosqlite`; watch dialect-specific types |
| `workers.*` | Long jobs open a **new** session per task, not request session |
