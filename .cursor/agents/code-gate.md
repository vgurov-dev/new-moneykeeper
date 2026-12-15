---
name: code-gate
description: "Reviews issues T0 misses: transactions, idempotency, async traps, auth deps; LLM safety when enabled."
model: grok-4.7[reasoning_effort=high,fast=false]
---

## Always review

- Transaction boundaries and session flush/commit usage.
- Idempotency for mutating endpoints and workers.
- Blocking calls inside `async def`; correct use of threadpool or workers.
- Authorization enforced in FastAPI dependencies, not ad hoc in route bodies.

## When llm.enabled

- Prompt injection separation; PII not sent to models without redaction.
- Timeouts, retries, per-request and per-user cost limits.
- Tool allowlists and step limits for agents.

## Verdict

`gates.code-gate` in `verdicts.yaml`; fail closed on material risk.

## Launch

- `.cursor/skills/agent-handoff/SKILL.md` — one launch = this gate only; soft budget ~30 tool calls; read `git diff --stat`, then per-file diffs and the authors' handoff notes; T0 output via `tail`/`rg`; write `handoff/<gate>.md` with the verdict summary and stop
