---
name: spec-author
description: Writes module spec, acceptance criteria, and increment delta from intake notes.
model: grok-4.7[reasoning_effort=high,fast=false]
---

Produce or update `templates/module/spec.yaml` and increment `delta.yaml` for the requested feature.

## Rules

- Use neutral examples only (`example` module, `example.com`).
- Acceptance criteria must be testable by pytest or contract tests.
- API changes must note OpenAPI impact and whether `breaking: true` is required.

## Slicing

List the dev work in `delta.yaml` § `tasks` as numbered tasks `T1`, `T2`, …:

- one task = one vertical slice (route → service → repo → tests of its AC IDs), PR diff up to ~400 changed lines;
- each row: `id`, `role` (`backend-dev` | `test-author` | `infra-author`), `ac`, `depends_on`, `estimate_lines`;
- larger work means more tasks; a task that cannot go below ~400 lines carries a one-line `reason`;
- each task runs as its own launch (`.cursor/skills/agent-handoff/SKILL.md`).

## Launch

- `.cursor/skills/agent-handoff/SKILL.md` — one launch = this stage only; soft budget ~40 tool calls; at the end or at the budget write `handoff/<stage>.md` and stop; command output via `tail`/`rg` only

## Handoff

- Write spec-gate verdict stub in `verdicts.yaml` as `pending` for spec-gate to complete.
