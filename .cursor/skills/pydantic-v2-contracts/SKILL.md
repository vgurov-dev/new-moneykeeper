---
name: pydantic-v2-contracts
description: "Use when defining API request/response models, validation, or ORM-to-API mapping; triggers include schemas.py, Field, ConfigDict strict, TypeAdapter, model_validate, separate ORM vs API types."
---

# pydantic-v2-contracts

## When to use

`app/modules/*/schemas.py` and any inbound body/query models. Complements **fastapi-backend-delivery** and **openapi-contract-gate**.

## Rules

- **MUST** use Pydantic v2 (`model_config = ConfigDict(...)` not class `Config`).
- **MUST** keep API models separate from SQLAlchemy models; map in services with `ModelOut.model_validate(orm, from_attributes=True)` when appropriate.
- **MUST** prefer `strict=True` on external input models where types must not coerce silently.
- **MUST** use `Field(..., ge=, le=, pattern=)` for constraints visible in OpenAPI.
- **MUST NOT** return ORM instances from routes or use ORM models as `response_model`.
- **MUST NOT** use deprecated `.dict()` / `.parse_obj`; use `model_dump()` / `model_validate()`.

## API input model

```python
from pydantic import BaseModel, ConfigDict, Field

class ItemCreate(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)
    quantity: int = Field(ge=1, le=10_000)
```

## ORM → API

```python
class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
```

## Inbound JSON without route model

```python
from pydantic import TypeAdapter

adapter = TypeAdapter(list[ItemCreate])
items = adapter.validate_python(raw_payload)
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Shared class for DB + API | Split `models.py` vs `schemas.py` |
| `strict=False` on money/count fields | `strict=True` + validators |
| Mutating validated model in router | Copy-on-write in service |

## Code-gate checklist

- [ ] New fields have `Field` descriptions for OpenAPI
- [ ] Breaking renames go through delta.yaml
- [ ] No circular imports schema → models

## `check.sh` coverage

- **pyright** on `schemas.py`
- **openapi-snapshot** reflects constraints

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.enabled` | Structured LLM outputs are separate Pydantic models in `app/core/llm` |
| `pyright: strict` | No untyped `dict` payloads in public APIs |
