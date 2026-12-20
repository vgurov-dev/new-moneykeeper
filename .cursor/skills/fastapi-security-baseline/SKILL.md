---
name: fastapi-security-baseline
description: "Use when changing auth, settings, CORS, request size limits, or secrets handling; triggers include security.py, pydantic-settings, SecretStr, CORSMiddleware, ENV_KIND, .env.example."
---

# fastapi-security-baseline

## When to use

`app/core/settings.py`, `app/core/security.py`, middleware setup in `main.py`, and any dependency that reads credentials.

## Rules

- **MUST** load config through a single `pydantic-settings` `BaseSettings` class; no scattered `os.environ` reads.
- **MUST** type secrets as `SecretStr` and never log `.get_secret_value()` output.
- **MUST** enforce CORS allowlist from settings; **MUST NOT** use `allow_origins=["*"]` with credentials.
- **MUST** cap upload and JSON body size via middleware, reverse proxy, or Starlette limits documented in ADR.
- **MUST** validate auth in FastAPI dependencies, not inside route bodies.
- **MUST** keep `.env.example` names-only; real values only in local `.env` or stand secrets (**docs/kit/secrets-sops.md**).
- **MUST NOT** commit API keys, `DATABASE_URL` with passwords, or production hostnames.

## Settings

```python
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: SecretStr
    cors_origins: list[str] = ["http://localhost:3000"]
    max_upload_bytes: int = 5_000_000
```

## CORS

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Secret in traceback | `SecretStr` + structured logging redaction |
| Auth check copy-pasted per route | `Depends(require_scope("items:write"))` |
| Trusting client `Content-Length` only | Server-side limit enforced |

## Code-gate checklist

- [ ] New env vars documented in `.env.example`
- [ ] `ENV_KIND` is `dev` or `stand` for agent work
- [ ] **gitleaks** clean on template tree

## `check.sh` coverage

- **gitleaks detect**
- **ruff** security rules (`S` band) via **python-quality-gates**

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.enabled` | Add provider API keys to settings as `SecretStr`; see **llm-safety-and-cost** |
| `runtime.mode: compose` | CORS origins include local dev UI only |
