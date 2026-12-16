## Summary

## Kit verification (paste output)

- [ ] `python3 scripts/ci/validate-process-kit.py --run-self-tests`
- [ ] `python3 scripts/ci/check-model-routing.py`
- [ ] `python3 -m unittest discover scripts/ci/tests`
- [ ] `python3 scripts/ci/token-baseline.py --check --strict`
- [ ] `bash scripts/ci/lint-shell-scripts.sh`
- [ ] `cd templates/app && uv sync && bash scripts/check.sh`
- [ ] `rg` anonymization audit clean

## Gates / verdicts

Link `verdicts.yaml` updates if applicable.
