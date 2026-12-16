---
name: llm-evals
description: "Use when creating golden eval sets or regression checks for LLM features; triggers include evals/*.jsonl, scripts/evals.sh, LLM-as-judge rubric, budget_usd, baseline comparison, manual-only runs."
---

# llm-evals

## When to use

`llm.evals.enabled: true` in profile. Evals live under `evals/<feature>/`. **Never** run automatically in `check.sh` unless profile explicitly changes (default: **manual only**).

## Rules

- **MUST** store golden cases as **JSONL** (`input`, `expected`, optional `metadata`).
- **MUST** define metrics: exact match, regex, JSON schema check, and optional **LLM-as-judge** with written rubric file.
- **MUST** respect `llm.evals.budget_usd` per run; abort when spend exceeds cap.
- **MUST** write reports to `evals/reports/<timestamp>/` with score summary.
- **MUST** compare to committed **baseline** file; fail regression when below threshold.
- **MUST NOT** invoke eval script in default CI (`run_on: manual`).

## JSONL line

```json
{"input": {"text": "summarize hello"}, "expected": {"title": "hello"}, "tags": ["smoke"]}
```

## Run

```bash
bash scripts/evals.sh --feature summarize --budget-usd 0.50
```

## Judge rubric (excerpt)

```text
Score 1 if answer cites only provided context; 0 if hallucinated fact.
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Eval calls prod index | Isolated fixtures |
| No baseline update process | ADR + intentional baseline bump PR |
| Unbounded judge loops | Cap calls in evals.sh |

## Code-gate checklist

- [ ] Rubric reviewed by human
- [ ] Regression threshold documented
- [ ] PR states eval run/no-run

## `check.sh` coverage

Does **not** run evals by default. Schema tests may validate JSONL parses.

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.evals.run_on: manual` | Agents note "evals not run" |
| `budget_usd` | Hard stop in `evals.sh` |
| `llm.enabled: false` | Evals skipped entirely |
