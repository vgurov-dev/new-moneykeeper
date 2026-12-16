# Audit gates checklist

## Before PR

- [ ] `bash .cursor/scripts/preflight.sh`
- [ ] `bash scripts/check.sh` green in application root
- [ ] OpenAPI delta reviewed if `breaking: true`
- [ ] ADR linked if new import-linter edge
- [ ] Verdict YAML updated for gates run

## Kit repository

- [ ] `validate-process-kit.py --run-self-tests`
- [ ] `token-baseline.py --check --strict`
- [ ] No real org or domain names in diff (`rg` audit)

## LLM (`llm.enabled: true`)

- [ ] Eval budget in profile respected
- [ ] No live LLM calls in default `check.sh`
- [ ] PII redaction and cost limits documented in module spec
