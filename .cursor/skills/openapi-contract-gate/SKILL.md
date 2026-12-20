---
name: openapi-contract-gate
description: "Use when changing public HTTP contracts, response models, or OpenAPI snapshots; run openapi-snapshot.py and oasdiff breaking against base; set breaking:true in delta.yaml when intentional."
---

# openapi-contract-gate

## When to use

Any PR that touches `router.py`, `schemas.py`, global OpenAPI metadata, or `templates/app/docs/api/openapi.json`. Applies when `gates.openapi_snapshot: true` in the profile.

## Rules

- **MUST** keep the committed snapshot at `docs/api/openapi.json` (app tree) in sync with the live schema.
- **MUST** regenerate via `python3 scripts/ci/openapi-snapshot.py --write --app-root <app-root>`.
- **MUST** compare to base branch with `oasdiff breaking` when the binary is available (`templates/app/scripts/check.sh` optional step).
- **MUST** document intentional breaking changes in `templates/module/increments/*/delta.yaml` with `breaking: true` and justification.
- **MUST NOT** weaken consumer guarantees (removing fields, tightening enums without version bump) without `breaking: true`.
- **MUST NOT** hand-edit `openapi.json` except after generator failure with a note in PR.

## Snapshot check (CI-local)

```bash
python3 scripts/ci/openapi-snapshot.py --check --app-root templates/app
```

## delta.yaml breaking flag

```yaml
openapi:
  breaking: true
  justification: "Remove deprecated status filter; clients must use state=."
```

## oasdiff (optional local)

```bash
oasdiff breaking docs/api/openapi.base.json docs/api/openapi.json
```

Base file comes from the merge target branch during `check.sh` when configured.

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Changed schema, stale JSON | Regenerate snapshot in same PR |
| Silent rename of query param | Treat as breaking or add alias period |
| `breaking: false` with removed property | Set `breaking: true` + migration note |

## Code-gate checklist

- [ ] Snapshot diff reviewed field-by-field
- [ ] Breaking changes match delta.yaml
- [ ] Problem+json error schema still documented if shared components changed

## `check.sh` coverage

- `openapi-snapshot.py --check`
- Optional: `oasdiff breaking` (SKIP with message if binary missing)

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `gates.openapi_snapshot: false` | Snapshot step skipped by policy — still recommended for HTTP services |
| `llm.enabled` | Include streaming/SSE routes in same snapshot rules |

Pair with **fastapi-backend-delivery** and **pydantic-v2-contracts**.
