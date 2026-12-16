# Process documentation

This folder defines how the SDLC kit runs: pipeline phases, document flow, model routing, token budgets, and audit gates.

## Start here

1. Read [pipeline.md](pipeline.md) for phases, roles, and verdict files.
2. Read [project-profile-schema.md](project-profile-schema.md) and add `project-profile.yaml` to your app repo.
3. Copy kit paths from the repository root into your project (or use this repo as a submodule reference).
4. Run `bash .cursor/scripts/preflight.sh` and `bash scripts/check.sh` in the application tree.

## Files

| File | Purpose |
|------|---------|
| [pipeline.md](pipeline.md) | End-to-end delivery flow |
| [docflow.md](docflow.md) | Specs, deltas, ADRs, OpenAPI |
| [glossary.md](glossary.md) | Shared terms |
| [config.yaml](config.yaml) | Kit metadata |
| [rules.md](rules.md) | How always-on rules relate to skills |
| [audit-gates.md](audit-gates.md) | Human and agent gate checklist |
| [model-routing.md](model-routing.md) | Presets and agent models |
| [model-routing.yaml](model-routing.yaml) | Machine-readable routing |
| [token-budget.json](token-budget.json) | Always-on rule token cap |
| [process-kit-manifest.md](process-kit-manifest.md) | Layer 1 required paths |
