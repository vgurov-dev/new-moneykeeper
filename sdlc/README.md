# SDLC kit: Python + FastAPI

Anonymized process kit for building and evolving FastAPI services with Cursor agents, local quality gates, and optional LLM-application patterns. Targets **dev** and **stand** only; production is out of scope for agents and CI.

## What you get

- **Agents** (`.cursor/agents/`) — nine delivery roles plus `skill-factory` for kit maintenance
- **Skills** (`.cursor/skills/`) — FastAPI, SQLAlchemy, migrations, OpenAPI, pytest, security, observability; optional LLM layer when enabled in the profile
- **Rules** (`.cursor/rules/`) — short always-on constraints (token-budgeted)
- **Docs** (`docs/process/`, `docs/kit/`) — pipeline, gates, architecture, secrets
- **Templates** (`templates/app/`, `templates/module/`) — runnable app skeleton and module spec layout
- **Scripts** (`scripts/ci/`, `scripts/check.sh`) — kit validation, T0 application checks and `usage-by-agent.py` (Cursor usage per cloud agent)
- **Short agent launches** — one stage or task per launch, handoff through files: `.cursor/skills/agent-handoff/SKILL.md`, `docs/kit/agent-cost.md`

## Attach the kit to your project

1. Copy or subtree-merge this repository into your app repo (keep `.cursor/`, `docs/`, `scripts/ci/`, and templates as needed).
2. Copy `project-profile.example.yaml` → `project-profile.yaml` and set database, workers, gates, and `llm.enabled`.
3. Copy `AGENTS.example.md` → `AGENTS.md` for cloud agents.
4. Copy `templates/app/` into your app root (or align your existing layout with `docs/kit/architecture-layers.md`); container setup is described in `docs/kit/container-runtime.md`.
5. Copy `templates/app/.env.example` → `.env.example` and `.env` locally (never commit `.env`).
6. Run `bash .cursor/scripts/install.sh` then `bash .cursor/scripts/preflight.sh`.
7. Run `bash scripts/check.sh` — this is the merge proof; GitHub Actions are manual-only.

## Pipeline overview

```mermaid
flowchart LR
  spec[Spec + delta] --> specGate[spec-gate]
  specGate --> arch[architect ADR]
  arch --> impl[backend-dev + test-author + infra-author]
  impl --> codeGate[code-gate]
  codeGate --> accept[acceptance-gate]
  accept --> integrate[change-integration / PR]
```

Details: [docs/process/pipeline.md](docs/process/pipeline.md).

## Local verification (kit repo)

```bash
python3 scripts/ci/validate-process-kit.py --run-self-tests
python3 scripts/ci/check-model-routing.py
python3 -m unittest discover scripts/ci/tests
python3 scripts/ci/token-baseline.py --check --strict
bash scripts/ci/lint-shell-scripts.sh
cd templates/app && uv sync && bash scripts/check.sh
```

## Secrets

Use environment variable **names** only in docs and `.env.example`. Encrypted stand secrets: see [docs/kit/secrets-sops.md](docs/kit/secrets-sops.md).

## License

Use and adapt under your organization's policy; kit content uses neutral examples only (`example.com`, module `example`).