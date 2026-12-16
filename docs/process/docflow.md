# Document flow

## Module spec

`templates/module/spec.yaml` defines scope, acceptance criteria, and API surface references. Increments live under `templates/module/increments/<NNN>/`. Each increment directory holds `delta.yaml` (with the `tasks` list of dev slices), `verdicts.yaml` and `handoff/<task-id>.md` notes passed between short agent launches (skill `agent-handoff`; template `templates/module/increments/001/handoff.md`).

## Delta

`delta.yaml` records API and schema changes for an increment. `tasks` splits the work into vertical slices (`id`, `role`, `ac`, `depends_on`, `estimate_lines` up to ~400; `reason` when larger), one launch per task. Breaking OpenAPI changes require `breaking: true` and justification before `openapi-contract-gate` can pass.

## Data spec

`data-spec.yaml` holds entity descriptions and migration notes for the module.

## ADR

Cross-module dependencies require an ADR in `docs/adr/NNNN-short-title.md` using [0000-template.md](../adr/0000-template.md) (MADR).

## OpenAPI

Canonical snapshot: `docs/api/openapi.json` in the application repo (template under `templates/app/docs/api/`). Generated in CI check via `scripts/ci/openapi-snapshot.py`.

## API documentation

Human-oriented notes live in `docs/kit/api-contracts.md`; machine contract is OpenAPI plus import-linter layers.
