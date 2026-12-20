# Delivery pipeline

Phases are coordinated by `pipeline-orchestrator`. Each gate writes verdicts to YAML under the module increment (see `templates/module/increments/001/verdicts.yaml`).

## Phases

| Phase | Roles | Output |
|-------|-------|--------|
| Intake | pipeline-orchestrator | Branch name, profile check, preflight |
| Specification | spec-author → spec-gate | `spec.yaml`, `delta.yaml`, spec verdict |
| Architecture | architect | ADR if new cross-module dependency; import-linter contracts |
| Implementation | backend-dev, test-author, infra-author | Code, tests, Dockerfile/compose |
| Code review | code-gate | Verdict: transactions, idempotency, async, auth deps; LLM checks if enabled |
| Acceptance | acceptance-gate | Behaviour vs spec; contract tests green |
| Integration | change-integration skill | PR description with check outputs |

## Launches: one stage or task per run

A cloud-agent launch is one unit of paid work, and every step of a thread re-reads its whole context. So one launch does **one stage or one dev task `T<n>`** and stops; work moves between launches only through repository files (skill `agent-handoff`; cost and measurement: `docs/kit/agent-cost.md`).

| Launch | Reads | Ends with |
|--------|-------|-----------|
| `pipeline-orchestrator` (one wave) | `verdicts.yaml`, `delta.yaml` § `tasks`, handoff notes, `git log` | launch prompt for the next stage in `handoff/orchestrator.md` |
| author stage (`spec-author`, `architect`) | previous handoff note, its inputs | artifact committed, `handoff/<stage>.md` |
| `backend-dev` / `test-author` / `infra-author` task `T<n>` | `delta.yaml` § `tasks` row, `spec.yaml` AC, ADRs, `handoff/T<n>.md` | slice code and tests committed and pushed, `handoff/T<n>.md` |
| gate | diff of its scope, T0 output, handoff notes | entry in `verdicts.yaml`, `handoff/<gate>.md` |

- **Step budget (soft):** orchestrator ~15 tool calls, authors and developers ~40, gates ~30. At the budget a launch hands off with status `partial`; the next launch of the same role continues from the note.
- **Slicing:** `spec-author` splits dev work into tasks in `delta.yaml` § `tasks`, one vertical slice each, PR diff up to ~400 changed lines; `spec-gate` fails dev work without tasks or with an oversized task.
- **Handoff note:** `increments/<NNN>/handoff/<task-id>.md` from `templates/module/increments/001/handoff.md`: status, done, next step, checks, open risks, files touched, agent, branch and head SHA.
- **Orchestrator:** reads state from files only and never reads full diffs or long logs.
- **Checkpoints:** each task ends on a commit and push, so the next launch starts from the remote branch.

## Gates vs T0

**T0** (`scripts/check.sh`): ruff, pyright, import-linter, deptry, pytest coverage, alembic (or yoyo uniqueness), OpenAPI snapshot, pip-audit, gitleaks.

**Agent gates** catch design issues T0 cannot: transaction boundaries, idempotency, authorization placement, prompt injection and cost limits when `llm.enabled`.

## Verdict files

Each gate appends to `verdicts.yaml`:

```yaml
gates:
  spec-gate:
    status: pass # pass | fail | waive
    at: "2026-01-01T00:00:00Z"
    notes: "neutral summary"
```

## Environment guard

All automation assumes `ENV_KIND` is `dev` or `stand`. Production endpoints and credentials are forbidden in agent instructions and hooks.
