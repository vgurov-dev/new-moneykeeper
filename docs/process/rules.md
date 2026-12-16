# Rules and skills

**Always-on rules** (`.cursor/rules/*.mdc`) load every session. Keep them short; total budget is in [token-budget.json](token-budget.json), enforced by `scripts/ci/token-baseline.py --check --strict`.

**Skills** load on demand when tasks match their description. Implementation detail belongs in skills, not in rules.

| Rule file | Topic |
|-----------|--------|
| `python-quality-and-check.mdc` | Run `scripts/check.sh`; no skipping T0 without explicit SKIP in script |
| `module-layers.mdc` | Module layout and service boundaries |
| `migrations.mdc` | Safe schema changes |
| `git-discipline.mdc` | Branches, PRs, no main push |
| `no-prod-secrets.mdc` | ENV_KIND and secret handling |
