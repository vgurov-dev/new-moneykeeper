---
name: git-branch-handoff-preflight
description: "Use before cloud agent handoff or starting implementation; run preflight.sh, fetch base branch, confirm .env.example, run check.sh baseline, list subagent roles and models in the report."
---

# git-branch-handoff-preflight

## When to use

Step 0 in `AGENTS.example.md` and before **change-integration**. Cloud orchestrator runs this before spawning subagents.

## Rules

- **MUST** run `bash .cursor/scripts/preflight.sh` and fix failures before edits.
- **MUST** `git fetch origin <base>` and branch from fresh base (no stale default branch).
- **MUST** confirm `.env.example` exists with names-only variables.
- **MUST** run `bash scripts/check.sh` once on base or after bootstrap to know starting health.
- **MUST** list invoked subagent roles and **actual models** in the final report (see **docs/kit/cloud-environment.md** Launch model).
- **MUST** end each launch on a commit, a push and `handoff/<task-id>.md` (skill `agent-handoff`); a task `T<n>` ends on its own slice commit.
- **MUST NOT** use `--no-verify`, push to `main`, or production deploy commands.

## Preflight sequence

```bash
bash .cursor/scripts/install.sh
bash .cursor/scripts/preflight.sh
git fetch origin main
git checkout -b feature/example-increment-fedf origin/main
bash scripts/check.sh  # or templates/app/scripts/check.sh during kit dev
```

## Report snippet

```markdown
## Models
- pipeline-orchestrator: composer-2.5 (launcher explicit)
- backend-dev: composer-2.5[fast=false] (preset cloud-pro-lean)
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Coding on outdated main | Fetch + rebase |
| Missing `.env.example` entry | Add name + doc comment |
| Omit model list | Required for cloud audit |

## Code-gate checklist

- [ ] Preflight log archived in PR or agent summary
- [ ] Branch name follows team convention

## `check.sh` coverage

Establishes whether failures are pre-existing or introduced.

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `runtime.mode: compose` | Preflight may warn if compose not up — document SKIP |
| Active preset in profile | Overrides default model routing when specified |
