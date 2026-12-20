---
name: python-quality-gates
description: "Use when interpreting or fixing T0 local gates: ruff, pyright strict, import-linter, deptry, pytest-cov, pip-audit, gitleaks; triggers include scripts/check.sh failures, waivers, project-profile gates.*."
---

# python-quality-gates

## When to use

Any change before merge: local proof is `bash scripts/check.sh` in the app repo. Kit repo also runs root `scripts/check.sh` and CI scripts listed in README.

## Rules

- **MUST** run the full `check.sh` stack before handoff; fix findings or record waivers in PR + `verdicts.yaml`.
- **MUST** keep **ruff** enabled including `S` (bandit-style) rules on `app/` and `tests/`.
- **MUST** satisfy **pyright** at profile strictness on `app/`.
- **MUST** honor **import-linter** contracts; contract changes need ADR (**architecture-layers**).
- **MUST** meet `gates.coverage_min` (default 80) unless waived.
- **MUST NOT** weaken gates in `project-profile.yaml` without ADR and human approval.
- **MUST NOT** skip hooks with `--no-verify` (forbidden in cloud kit).

## Typical failure order

1. `ruff check` / `ruff format --check`
2. `pyright app`
3. `lint-imports`
4. `deptry .`
5. `pytest` + coverage
6. Alembic + OpenAPI snapshot
7. `pip-audit` / `gitleaks`

## Waiver note (PR body)

```text
Waiver: deptry flags optional dev dependency X — tracked in verdicts.yaml, expires next increment.
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| `# type: ignore` storm | Proper types or narrow ignore with comment |
| Disable `S` rules globally | Fix issue or per-line with justification |
| Lower coverage threshold in PR | Fix tests or formal waiver |

## Code-gate checklist

- [ ] `check.sh` green locally
- [ ] No new high/critical **pip-audit** without pin or ADR
- [ ] Import-linter still passes

## `check.sh` coverage

This skill describes the aggregate; each step maps to other skills (migrations, OpenAPI, LLM fakes).

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `gates.coverage_min` | `--cov-fail-under` in check.sh |
| `gates.pyright: strict` | `pyright app` strict mode |
| `gates.openapi_snapshot: true` | OpenAPI check enforced |
