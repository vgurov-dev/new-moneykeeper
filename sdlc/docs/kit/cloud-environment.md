# Cloud environment

Cursor Cloud Agents use this kit from the repository default branch. Stable install steps and hooks keep agent VMs predictable.

## Environment manifest

`.cursor/environment.json` defines install and startup. The kit expects:

1. `bash .cursor/scripts/install.sh` — Python 3.12 via uv, optional tools (see below)
2. `bash .cursor/scripts/preflight.sh` — git, uv, `.env.example`, `ENV_KIND`

Application proof remains `bash scripts/check.sh` in the app tree (or `templates/app` while developing the kit).

## Launch model

Cloud agent runs depend on **which model executes the main thread** vs **subagent roles**:

| Actor | Model source |
|-------|----------------|
| **Main cloud agent thread** | Model **explicitly passed at launch** by the spawning side. If omitted, the Cursor account **default model** is used. |
| **Kit subagent roles** (`.cursor/agents/*.md`) | `model:` in each role's YAML frontmatter, validated against `docs/process/model-routing.yaml` presets. |

Operational rules:

1. **Always launch** the coordinating cloud agent with an **explicit model** from the active preset — for `cloud-pro-lean`, use `composer-2.5`. Do **not** rely on unnamed launches for production kit work.
2. Do **not** use `high`, `fast`, or **max mode** variants for routine kit delivery unless human policy explicitly overrides.
3. Frontmatter `model:` on agent files applies to **subagents only**, not to the parent thread's model.
4. **Invalid agent frontmatter** (missing keys, bad YAML) causes the role to **inherit the parent's model** at runtime; `validate-process-kit.py` and `check-model-routing.py` catch drift in CI.
5. Set the Cursor account **default model** to `composer-2.5` so accidental unnamed launches stay on the lean preset.
6. Role files pin the Fast variant off: `composer-2.5[fast=false]`, `grok-4.7[reasoning_effort=high,fast=false]`. A bare `grok-4.7` or `composer-2.5` runs the Fast variant (billed 2x), and an unknown key in the brackets silently falls back to the parent model; `check-model-routing.py` fails on both.
7. Launch subagents **by name, without a `model` argument**: a model passed at launch overrides the role file.
8. Subagents run shell commands in the **foreground**. When a background command finishes, the automatic follow-up turn runs on the default (Fast) variant. Background is allowed only for a long-lived dev server the task explicitly requires.

Preset reference: [docs/process/model-routing.yaml](../process/model-routing.yaml) and [model-routing.md](../process/model-routing.md).

Reporting: the handoff report **must** list each invoked role and the **actual model** used (launcher model for the main thread, frontmatter/preset for subagents). See `AGENTS.example.md`.

## Install script behavior

`bash .cursor/scripts/install.sh`:

- Installs uv and Python 3.12
- Syncs kit and `templates/app` dependencies when `pyproject.toml` exists
- **Best-effort** optional tools: `shellcheck`, `gitleaks` (see script output if install fails — not fatal)

## Preflight

`bash .cursor/scripts/preflight.sh` verifies:

- `git`, `python3`, `uv`
- `.env.example` present (names only)
- `ENV_KIND` is `dev` or `stand`

## Guards (`hooks.json`)

Blocks dangerous patterns, including:

- `git commit --no-verify`
- `git push` to `main`
- Obvious production deploy commands

Use **git-branch-handoff-preflight** before coding.

## Egress and data

Examples use neutral hosts (`localhost`, `example.com`). Agents must not call production APIs or paste real secrets.

LLM provider endpoints are for local human dev when enabled — **not** for default `check.sh`.

## Kit validation on cloud VMs

Before merging kit changes:

```bash
python3 scripts/ci/validate-process-kit.py --run-self-tests
python3 scripts/ci/check-model-routing.py
python3 -m unittest discover scripts/ci/tests
python3 scripts/ci/token-baseline.py --check --strict
bash scripts/ci/lint-shell-scripts.sh
cd templates/app && uv sync && bash scripts/check.sh
```

## Relation to skills

| Topic | Skill |
|-------|--------|
| Handoff | `git-branch-handoff-preflight` |
| PR packaging | `change-integration` |
| Gate ambiguity | `gate-fail-closed` |

## Profile overrides

If `project-profile.yaml` names a non-default model preset, document it in the PR; orchestrator still launches with an explicit parent model matching that preset's implementation tier.

## Short launches

One launch does one stage or one dev task and stops; work passes through handoff notes in the repository. Protocol: `.cursor/skills/agent-handoff/SKILL.md`; cost model and usage measurement from the dashboard CSV: `docs/kit/agent-cost.md`.
