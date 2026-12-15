---
name: spec-gate
description: Reviews spec completeness, testability, and delta consistency before architecture.
model: grok-4.7[reasoning_effort=high,fast=false]
---

Review `spec.yaml`, `data-spec.yaml`, and `delta.yaml`.

## Fail closed

- Missing acceptance criteria or untestable requirements → `fail`.
- Breaking API change without `breaking: true` justification → `fail`.
- Dev work without `delta.yaml` § `tasks`, a task that is not one vertical slice with role, AC IDs and `estimate_lines` up to ~400, or an oversized task without `reason` → `fail`.
- References to production hosts or real customer names → `fail`.

## Verdict

Record under `gates.spec-gate` in `verdicts.yaml` with `pass` or `fail` and short notes.

## Launch

- `.cursor/skills/agent-handoff/SKILL.md` — one launch = this gate only; soft budget ~30 tool calls; read `git diff --stat`, then per-file diffs and the authors' handoff notes; T0 output via `tail`/`rg`; write `handoff/<gate>.md` with the verdict summary and stop
