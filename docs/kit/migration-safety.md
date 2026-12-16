# Migration safety

Schema changes must be deployable without downtime and reversible in review. The kit supports **Alembic** (SQLAlchemy) and **yoyo** (`orm: none`).

Primary skill: **alembic-migration-safety**. Process rule: `.cursor/rules/migrations.mdc`.

## Alembic (default template)

When `db.orm: sqlalchemy` and `migrations.tool: alembic`:

| Rule | Enforcement |
|------|-------------|
| Single head | `scripts/ci/check-alembic-heads.py`, `alembic heads` |
| No app logic in revisions | Code review |
| SQLite alters in batch mode | `render_as_batch=True` in `env.py` |
| Roundtrip | `upgrade head` → `downgrade -1` → `upgrade head` |

Local T0 (`templates/app/scripts/check.sh`):

```bash
alembic upgrade head
alembic check
python3 ../../scripts/ci/check-alembic-heads.py .
```

## Expand / contract playbook

1. **Expand** — add nullable column or table; deploy code reading/writing new fields optionally.
2. **Backfill** — SQL `UPDATE` or background job; avoid HTTP inside migrations.
3. **Contract** — add NOT NULL, drop old column only after no code references it.

Never drop a column in the same release that still selects it.

## yoyo (`orm: none`)

SQL files with unique version prefixes:

```text
migrations/001_create_items.sql
migrations/002_add_code_index.sql
```

CI should reject duplicate version ids. Keep migrations idempotent where supported (`IF NOT EXISTS`).

## Engine differences

| Engine | Note |
|--------|------|
| Postgres (stand) | Preferred for parity |
| SQLite (dev/CI) | Batch alters required |

## Coordination with API

Renaming exposed fields requires OpenAPI/delta workflow (**openapi-contract-gate**), not only DB renames.

State enum changes pair with **domain-state-machine** migrations (check constraints or app-level validation).

## Failure handling

| Symptom | Action |
|---------|--------|
| Two heads | Merge revision; rebase branch |
| Failed upgrade mid-deploy | Runbook per ADR; avoid data-destructive auto-fix |
| Drift `alembic check` | Regenerate or fix models |

## Checklist (PR)

- [ ] Single head confirmed in CI log
- [ ] Roundtrip noted for reviewers
- [ ] Expand/contract phases described for destructive ops
- [ ] Profile `migrations.tool` matches files changed

## Related

- **sqlalchemy-2-async-patterns** — runtime ORM
- **python-quality-gates** — alembic steps in `check.sh`
