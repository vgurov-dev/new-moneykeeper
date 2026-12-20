# Quality gates (T0)

T0 is the automated proof in `scripts/check.sh`. It is the merge gate for agents; GitHub Actions in the kit repo are manual triggers only.

## Command

```bash
bash scripts/check.sh
```

Template app path:

```bash
cd templates/app && bash scripts/check.sh
```

Environment variables:

| Var | Default | Purpose |
|-----|---------|---------|
| `COVERAGE_MIN` | from profile / `80` | pytest `--cov-fail-under` |
| `DATABASE_URL` | sqlite file | Alembic in CI |

## Step matrix

| Step | Tool | Skill reference |
|------|------|-----------------|
| Lockfile | `uv lock --check` | — |
| Lint | `ruff check`, `ruff format --check` | **python-quality-gates** |
| Types | `pyright app` | **pydantic-v2-contracts** |
| Layers | `lint-imports` | **architecture-layers** |
| Dependencies | `deptry .` | **python-quality-gates** |
| Tests | `pytest -n auto --cov` | **pytest-async-testing** |
| Migrations | `alembic upgrade head`, `check` | **alembic-migration-safety** |
| OpenAPI | `openapi-snapshot.py --check` | **openapi-contract-gate** |
| Optional break | `oasdiff breaking` | **openapi-contract-gate** |
| CVE scan | `pip-audit` | **fastapi-security-baseline** |
| Secrets scan | `gitleaks` | **fastapi-security-baseline** |

Missing binaries print `SKIP: <tool> not installed` — integration PRs should minimize skips on required tools.

## SKIP vs fail

| Outcome | Meaning |
|---------|---------|
| Command fails | Fix code or waive via **gate-fail-closed** |
| SKIP | Tool absent; acceptable only when documented in PR |

`oasdiff` SKIP is explicit in template `check.sh` when binary missing.

## LLM and evals

T0 **never** calls live LLM APIs (**llm-testing-without-network**).

`scripts/evals.sh` runs outside T0 when humans trigger evals (**llm-evals**). Profile: `llm.evals.run_on: manual`.

## Agent gates (semantic)

T0 does not replace:

| Gate | Covers |
|------|--------|
| spec-gate | Requirements completeness |
| code-gate | Architecture, security, contracts |
| acceptance-gate | End-to-end behavior |

Verdicts live in `templates/module/increments/*/verdicts.yaml`.

## Kit repo checks (meta)

When changing the kit itself:

```bash
python3 scripts/ci/validate-process-kit.py --run-self-tests
python3 scripts/ci/check-model-routing.py
python3 scripts/ci/token-baseline.py --check --strict
bash scripts/ci/lint-shell-scripts.sh
```

## Waivers

Weakening gates in `project-profile.yaml` requires ADR. One-off failures require human waiver text in `verdicts.yaml` (**gate-fail-closed**).

## Profile knobs

```yaml
gates:
  coverage_min: 80
  pyright: strict
  openapi_snapshot: true
```

Disabling `openapi_snapshot` does not remove HTTP contract discipline — it only skips the automated check.
