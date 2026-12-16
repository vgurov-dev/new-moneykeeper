# Process kit manifest (Layer 1)

Layer 1 paths are required for `scripts/ci/validate-process-kit.py`. Optional paths (for example LLM skills) activate when `llm.enabled` is true in the project profile.

## Root

- `README.md`
- `AGENTS.example.md`
- `project-profile.example.yaml`
- `.env.example`

## Cursor configuration

- `.cursor/environment.json`
- `.cursor/hooks.json`
- `.cursor/scripts/install.sh`
- `.cursor/scripts/preflight.sh`
- `.cursor/scripts/guard-shell.sh`

## Agents (10)

- `.cursor/agents/pipeline-orchestrator.md`
- `.cursor/agents/spec-author.md`
- `.cursor/agents/spec-gate.md`
- `.cursor/agents/architect.md`
- `.cursor/agents/backend-dev.md`
- `.cursor/agents/test-author.md`
- `.cursor/agents/infra-author.md`
- `.cursor/agents/code-gate.md`
- `.cursor/agents/acceptance-gate.md`
- `.cursor/agents/skill-factory.md`

## Always-on rules

- `.cursor/rules/python-quality-and-check.mdc`
- `.cursor/rules/module-layers.mdc`
- `.cursor/rules/migrations.mdc`
- `.cursor/rules/git-discipline.mdc`
- `.cursor/rules/no-prod-secrets.mdc`

## Core skills

- `.cursor/skills/fastapi-backend-delivery/SKILL.md`
- `.cursor/skills/pydantic-v2-contracts/SKILL.md`
- `.cursor/skills/sqlalchemy-2-async-patterns/SKILL.md`
- `.cursor/skills/alembic-migration-safety/SKILL.md`
- `.cursor/skills/openapi-contract-gate/SKILL.md`
- `.cursor/skills/pytest-async-testing/SKILL.md`
- `.cursor/skills/python-quality-gates/SKILL.md`
- `.cursor/skills/async-and-background-work/SKILL.md`
- `.cursor/skills/fastapi-security-baseline/SKILL.md`
- `.cursor/skills/domain-state-machine/SKILL.md`
- `.cursor/skills/observability/SKILL.md`
- `.cursor/skills/gate-fail-closed/SKILL.md`
- `.cursor/skills/change-integration/SKILL.md`
- `.cursor/skills/git-branch-handoff-preflight/SKILL.md`
- `.cursor/skills/agent-handoff/SKILL.md`
- `.cursor/skills/skill-factory/SKILL.md`

## LLM skills (profile `llm.enabled: true`)

- `.cursor/skills/llm-gateway-and-structured-output/SKILL.md`
- `.cursor/skills/prompt-management/SKILL.md`
- `.cursor/skills/rag-pipeline/SKILL.md`
- `.cursor/skills/llm-evals/SKILL.md`
- `.cursor/skills/llm-testing-without-network/SKILL.md`
- `.cursor/skills/llm-safety-and-cost/SKILL.md`
- `.cursor/skills/agents-and-tool-calling/SKILL.md`

## Process documentation

- `docs/process/README.md`
- `docs/process/pipeline.md`
- `docs/process/docflow.md`
- `docs/process/glossary.md`
- `docs/process/config.yaml`
- `docs/process/rules.md`
- `docs/process/audit-gates.md`
- `docs/process/model-routing.md`
- `docs/process/model-routing.yaml`
- `docs/process/token-budget.json`
- `docs/process/project-profile-schema.md`
- `docs/process/process-kit-manifest.md`

## Kit documentation

- `docs/kit/architecture-layers.md`
- `docs/kit/api-contracts.md`
- `docs/kit/migration-safety.md`
- `docs/kit/container-runtime.md`
- `docs/kit/quality-gates.md`
- `docs/kit/cloud-environment.md`
- `docs/kit/secrets-sops.md`
- `docs/kit/token-baseline.md`
- `docs/kit/llm-applications.md`
- `docs/kit/agent-cost.md`

## ADR

- `docs/adr/0000-template.md`

## Templates

- `templates/module/spec.yaml`
- `templates/module/increments/001/delta.yaml`
- `templates/module/increments/001/verdicts.yaml`
- `templates/module/increments/001/handoff.md`
- `templates/module/data-spec.yaml`
- `templates/app/` (application skeleton)

## CI scripts

- `scripts/ci/validate-process-kit.py`
- `scripts/ci/check-model-routing.py`
- `scripts/ci/token-baseline.py`
- `scripts/ci/check-alembic-heads.py`
- `scripts/ci/openapi-snapshot.py`
- `scripts/ci/usage-by-agent.py`
- `scripts/ci/lint-shell-scripts.sh`
- `scripts/check.sh`
- `.github/workflows/kit-check.yml`
- `.github/pull_request_template.md`
