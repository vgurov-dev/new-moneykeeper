---
name: agent-handoff
description: "Short cloud-agent launches: one stage or one task per launch, work passed only through repo files (handoff note, verdicts.yaml, delta.yaml tasks). Step budget, stop-and-handoff, context hygiene. Use in every author, gate and orchestrator run."
---

# agent-handoff

One cloud-agent launch does one stage of the increment (or one dev task `T<n>`), writes a handoff note and stops. The next launch starts from repository files, not from chat history. Every step of a thread re-reads its whole accumulated context, so the cost of a session grows roughly with the square of its length; short launches keep it close to linear.

## When to use

- Every run of `pipeline-orchestrator`, an author role (`spec-author`, `architect`, `backend-dev`, `test-author`, `infra-author`) and a gate (`spec-gate`, `code-gate`, `acceptance-gate`).
- At the end of a stage, when a verdict is written, when the step budget is reached, or when the run is blocked.

## Launch unit

| Launch | Reads at start | Writes at end |
| --- | --- | --- |
| `spec-author`, `architect` | `spec.yaml`, `delta.yaml`, previous handoff note | its artifact + `handoff/<stage>.md` |
| `backend-dev`, `test-author`, `infra-author` task `T<n>` | `delta.yaml` § `tasks` row `T<n>`, `spec.yaml` AC, ADRs, `handoff/T<n>.md` if it exists | code and tests of the slice, commit, push, `handoff/T<n>.md` |
| gate (`spec-gate`, `code-gate`, `acceptance-gate`) | diff of its scope, T0 output, handoff notes | entry in `verdicts.yaml` + `handoff/<gate>.md` |
| `pipeline-orchestrator` | `verdicts.yaml`, `delta.yaml` § `tasks`, handoff notes, `git log --oneline -n 15` | launch prompt for the next stage in `handoff/orchestrator.md` |

Paths are relative to the increment directory `increments/<NNN>/`. The note is `handoff/<task-id>.md`, where `<task-id>` is `T<n>` for a dev task or the stage id (`spec`, `architecture`, `spec-gate`, `code-gate`, `acceptance-gate`, `orchestrator`). Template: `templates/module/increments/001/handoff.md`.

## Handoff note

Fill every section of the template; keep it under ~40 lines:

1. **Status** — `done` | `partial` (budget reached) | `blocked` + reason.
2. **Done** — 3–7 bullets with AC IDs.
3. **Next step** — one concrete action for the next launch: role, task id, first command.
4. **Checks** — command → result (`exit 0`, `42 passed, 0 failed`), one line each.
5. **Open risks** — what is unverified or fragile; an empty list is written `none`.
6. **Files touched** — paths, not diffs.
7. **Git** — cloud agent id, branch, head SHA after push.

The note is a summary, never a log dump: no stack traces, no full test output, no diffs.

## Stop and hand off

1. Run the fast local checks that apply to the slice (`bash scripts/check.sh` or its parts).
2. Commit your paths at the milestone (`git-discipline`; never `--no-verify`) and push (`git-branch-handoff-preflight`).
3. Write or update `handoff/<task-id>.md` and commit it together with the work.
4. Stop. Do not start the next stage in the same launch.

A `partial` handoff is normal work, not a failure: the next launch of the same role continues from **Next step**.

## Step budget

| Role | Soft budget per launch |
| --- | --- |
| `pipeline-orchestrator` | ~15 tool calls: one wave |
| `spec-author`, `architect`, `test-author`, `infra-author` | ~40 tool calls |
| `backend-dev` | ~40 tool calls or one task `T<n>`, whichever ends first |
| gates | ~30 tool calls |

Stop and hand off earlier when any of these holds:

- the same file or command output was already read twice;
- a fix attempt failed twice for the same reason (record it under **Open risks**);
- the task turns out larger than its slice (~400 changed lines): finish a coherent part, hand off `partial`, name the rest in **Next step**.

## Context hygiene

- Tests and builds: read only the tail or the failures — `bash scripts/check.sh 2>&1 | tail -n 40`, `uv run pytest -q 2>&1 | tail -n 40`, `... | rg -n "FAILED|Error" | head -n 40`.
- Logs: `tail -n 80` or `rg -n "<pattern>"`; never `cat` a whole log.
- Large files: `rg -n` for the symbol, then read the needed range (±40 lines); never read a file over ~300 lines whole.
- Do not re-read a file you have not changed since the last read.
- Search narrowly: `rg -n "<symbol>" <dir>` with a path and `-g` globs, not repository-wide listings.
- Diffs: `git diff --stat` first, then `git diff -- <path>` per file you need.
- Gates read the diff of the scope, T0 output and the authors' notes; the orchestrator reads verdict summaries and handoff notes, never diffs or full logs.

## Acceptable / Unacceptable

- **Acceptable:** a launch that ends with `partial`, a pushed commit and a clear **Next step**.
- **Unacceptable:** one launch that runs several stages; a handoff note with pasted logs; uncommitted work at stop; starting a stage without reading the previous handoff note.

## Related

- Cost model and usage measurement: `docs/kit/agent-cost.md`.
- Task slicing: `spec-author` § Slicing, checked by `spec-gate`.
