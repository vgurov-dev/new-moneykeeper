# Agent cost: short launches

The main cost of a cloud agent is cache read: on every step the model re-reads the whole accumulated context of the thread. Session cost therefore grows roughly with the square of its length, not linearly. The kit keeps sessions short: one launch is one stage of the increment or one dev task, and work passes between launches only through files in the repository.

## Launch scheme

| Launch | What it does | Ends with |
| --- | --- | --- |
| `pipeline-orchestrator` | reads `verdicts.yaml`, `delta.yaml` § `tasks`, handoff notes and recent `git log`; drives one wave | launch prompt for the next stage in `handoff/orchestrator.md` |
| author (`spec-author`, `architect`, `test-author`, `infra-author`) | its own stage | artifact, commit, `handoff/<stage>.md` |
| `backend-dev` (also `test-author` / `infra-author` on task rows) | one task `T<n>` from `delta.yaml` § `tasks` (a vertical slice, diff up to ~400 lines) | code and tests of the slice, commit and push, `handoff/T<n>.md` |
| gate | the diff of its scope + T0 output | entry in `verdicts.yaml`, `handoff/<gate>.md` |

- Handoff note: `increments/<NNN>/handoff/<task-id>.md` from `templates/module/increments/001/handoff.md`; protocol in `.cursor/skills/agent-handoff/SKILL.md`.
- Every role has a soft step budget: orchestrator ~15 tool calls, authors and developers ~40, gates ~30. At the budget the agent writes a note with status `partial` and stops; the next launch of the same role continues from **Next step**.
- Context hygiene: test output and logs through `tail` and `rg`, large files by range, no re-reads of unchanged files; the orchestrator never reads diffs or full logs.
- Slicing: `spec-author` splits dev work into tasks in `delta.yaml` § `tasks`; `spec-gate` rejects dev work without tasks or with an oversized task.
- Every launch gets an explicit model from the active preset (`cloud-environment.md` § Launch model). Subagents start by name without `model` (the role file pins `fast=false`) and run shell in the foreground, so no follow-up turn drops to the Fast variant.

Launch prompt for a stage:

```text
Increment <module>/<NNN>, role <role>, task <task-id>.
Start from increments/<NNN>/handoff/ (latest note) and verdicts.yaml.
Do only this stage per .cursor/skills/agent-handoff/SKILL.md, commit, push, update the handoff note and stop.
```

## Measuring usage per agent

The source is the CSV export of the Usage page in the Cursor dashboard. Required columns: `Date`, `Cloud Agent ID`, `Model`, `Input`, `Cache Read`, `Output`, `Total Tokens`.

```bash
# tokens and cache-read share per agent
python3 scripts/ci/usage-by-agent.py usage.csv --top 20
# per model
python3 scripts/ci/usage-by-agent.py usage.csv --by model
# dollar estimate: price per 1M tokens as MODEL=INPUT,CACHE_READ,OUTPUT (take them from the Cursor price table)
python3 scripts/ci/usage-by-agent.py usage.csv --price composer-2.5=0.5,0.1,2.5
```

How to read it:

- A cache-read share above ~90% for one agent means a long session: cut the stage or hand off earlier.
- An agent noticeably more expensive than its peers of the same role: read its handoff note and commit history for re-reads and repeated fix attempts.
- Cost per increment is the sum of the agents recorded in that increment's handoff notes (the `Agent` field in the header of the note).
- The `(no agent)` group has rows without a cloud agent (local and background requests); do not attribute them to increments.
