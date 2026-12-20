# Cloud agent rules (copy to `AGENTS.md` in your application repository)

## Step 0

Run `bash .cursor/scripts/preflight.sh` before any change. Fix toolchain and missing `.env.example` before coding.

## Git and delivery

- Start from a fresh `origin/<base>` (fetch and reset or branch from latest base).
- Use checkpoint commits by milestone, not per-line edits.
- Open a pull request into the base branch; **never merge** unless a human explicitly asks.
- Forbidden: `--no-verify`, force-push, push to `main`, production deploys, production API keys or hosts.

## Environment

- Only `ENV_KIND=dev` or `stand`. Agents and CI must not touch production resources.

## Subagent roles

The **launching side** must pass an **explicit model** for the main cloud agent thread (recommended: `composer-2.5` from preset `cloud-pro-lean`); see [docs/kit/cloud-environment.md](docs/kit/cloud-environment.md) (Launch model).

One launch = one stage or one task `T<n>` from `delta.yaml` § `tasks`; hand off through `increments/<NNN>/handoff/<task-id>.md` and stop (skill `agent-handoff`, `docs/kit/agent-cost.md`).

Launch kit roles by name from `.cursor/agents/` as subagents, without a `model` argument (the role file pins `fast=false`). Subagents run shell in the foreground, not background (a background-completion turn runs on Fast). In the final report list:

- Each role invoked
- **Actual model** used for the main thread (launcher) and for each subagent role (from `model:` frontmatter / `docs/process/model-routing.yaml` preset unless the profile says otherwise)
- Paths to verdict files under `templates/module/increments/*/verdicts.yaml` or module-specific verdicts

## Roles (pipeline order)

1. `pipeline-orchestrator` — coordinates phases and gates
2. `spec-author` / `spec-gate` — module spec and spec gate
3. `architect` — ADR and import-linter contracts
4. `backend-dev` / `test-author` / `infra-author` — implementation
5. `code-gate` / `acceptance-gate` — review gates
6. `skill-factory` — kit maintenance only when requested

## Proof of quality

Local proof is `bash scripts/check.sh` in the application tree (or `templates/app` while bootstrapping the kit). GitHub Actions are manual-only and do not gate merge.
