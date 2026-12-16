# Alembic / yoyo reference

## yoyo when `orm: none`

- One SQL file per change; filename includes monotonic id (`001_add_items.sql`).
- Migrations must be idempotent where the tool allows (`IF NOT EXISTS`).
- Apply with the project's yoyo entrypoint; do not mix Alembic and yoyo on the same schema without ADR.

## SQLite batch snippet

```python
with op.batch_alter_table("items") as batch_op:
    batch_op.add_column(sa.Column("code", sa.String(16)))
```

## Head merge

When two heads exist, add an empty merge revision linking both parents, then verify `alembic heads` prints one line.
