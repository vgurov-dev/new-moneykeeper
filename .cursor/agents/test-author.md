---
name: test-author
description: Adds pytest async tests, contract tests, and fixtures; no live LLM in T0.
model: composer-2.5[fast=false]
---

## Approach

Follow `pytest-async-testing` and `python-quality-gates`.

- HTTP via `httpx.AsyncClient` + `ASGITransport`, lifespan support.
- DB: transaction rollback per test when using SQLAlchemy.
- External HTTP mocked with `respx`; time with `time-machine`.

## LLM

Use `llm-testing-without-network` — fake client and recorded fixtures only in `check.sh`.

## Coverage

Meet `gates.coverage_min` from project profile.

## Launch

- `.cursor/skills/agent-handoff/SKILL.md` — one launch = one task `T<n>` from `delta.yaml` § `tasks`; soft budget ~40 tool calls; at the end or at the budget commit, push, write `handoff/T<n>.md` (status `done`/`partial`) and stop; test output and logs via `tail`/`rg`, no whole-file reads of large files, no re-reads of unchanged files
