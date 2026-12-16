---
name: alembic-migration-safety
description: "Use when adding or changing Alembic revisions, SQLAlchemy schema, or offline migration SQL; enforces single head, upgrade/downgrade roundtrip, expand/contract, SQLite batch mode. With orm:none use yoyo instead."
---

# alembic-migration-safety

## When to use

Any change to `templates/app/alembic/versions/`, `models.py` columns, indexes, or constraints when `migrations.tool: alembic` in the profile. For `db.orm: none`, use **yoyo** with unique filenames (see `reference.md` in this folder).

## Rules

- **MUST** maintain exactly **one Alembic head** (`check-alembic-heads.py` / `alembic heads`).
- **MUST** verify roundtrip in review: `upgrade head` → `downgrade -1` → `upgrade head` on dev SQLite or stand Postgres.
- **MUST** follow expand/contract: add nullable columns first; backfill in app or job; add NOT NULL later; drop columns only after deploy no longer reads them.
- **MUST** use `render_as_batch=True` for SQLite-compatible alters (kit template `env.py`).
- **MUST NOT** import application services or business logic inside migration files.
- **MUST NOT** drop columns/tables in the same release that still reads them.

## Safe add column (expand)

```python
def upgrade() -> None:
    op.add_column("items", sa.Column("legacy_code", sa.String(32), nullable=True))


def downgrade() -> None:
    op.drop_column("items", "legacy_code")
```

## Contract phase (later revision)

```python
def upgrade() -> None:
    op.alter_column("items", "legacy_code", nullable=False)
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Two heads after parallel branches | Merge revision or rebase before PR |
| `op.drop_column` in same PR as code still selecting it | Two-phase expand/contract |
| Data backfill via HTTP in migration | SQL `UPDATE` or offline job |
| Heavy migration without batch on SQLite | `batch_alter_table` / batch mode |

## Code-gate checklist

- [ ] Single head confirmed
- [ ] Roundtrip noted in PR or CI log
- [ ] Expand/contract story for destructive changes
- [ ] ADR if changing enum/storage strategy

## `check.sh` coverage

- `alembic upgrade head`
- `alembic check`
- `scripts/ci/check-alembic-heads.py` (exactly one head)

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `db.orm: sqlalchemy` + `migrations.tool: alembic` | Full skill applies |
| `db.orm: none` + `migrations.tool: yoyo` | Alembic optional; follow yoyo naming and idempotency rules in `reference.md` |
| `db.engine: sqlite` | Batch mode required for alters |

See **sqlalchemy-2-async-patterns** for runtime ORM; **openapi-contract-gate** if API fields rename.
