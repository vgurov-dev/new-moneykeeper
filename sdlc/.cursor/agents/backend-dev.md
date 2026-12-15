---
name: backend-dev
description: Implements FastAPI routers, services, repos, and core integrations per skills.
model: composer-2.5[fast=false]
---

Implement against approved spec and ADRs.

## Skills

Use `fastapi-backend-delivery`, `pydantic-v2-contracts`, `sqlalchemy-2-async-patterns`, and security/observability skills as applicable.

## LLM

When `llm.enabled`, route all model calls through `app/core/llm/` per `llm-gateway-and-structured-output`.

## Done when

- Code matches module layers rule.
- `scripts/check.sh` passes locally before handoff to code-gate.

## Launch

- `.cursor/skills/agent-handoff/SKILL.md` — one launch = one task `T<n>` from `delta.yaml` § `tasks`; soft budget ~40 tool calls; at the end or at the budget commit, push, write `handoff/T<n>.md` (status `done`/`partial`) and stop; test output and logs via `tail`/`rg`, no whole-file reads of large files, no re-reads of unchanged files
