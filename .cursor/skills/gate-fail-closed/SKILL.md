---
name: gate-fail-closed
description: "Use when a pipeline gate outcome is unclear, tooling errors, or ambiguous criteria; default verdict is fail until resolved. Triggers include verdicts.yaml, spec-gate, code-gate, waiver notes."
---

# gate-fail-closed

## When to use

Spec-gate, code-gate, acceptance-gate, and local CI interpretation. When in doubt, record `fail` and block merge.

## Rules

- **MUST** record gate verdicts in `templates/module/increments/<id>/verdicts.yaml` (or module copy).
- **MUST** treat tooling crashes, missing binaries without documented SKIP, and ambiguous specs as **fail**.
- **MUST** require a human-written waiver note for any intentional fail override.
- **MUST NOT** mark `pass` when `check.sh` was not run or failed.
- **MUST NOT** silence failures by disabling checks in the same PR without ADR.

## verdicts.yaml shape

```yaml
spec-gate:
  status: pass
  at: "2026-01-01T00:00:00Z"
code-gate:
  status: fail
  reason: "OpenAPI snapshot drift; regen pending"
  waiver: null
```

## Waiver

```yaml
code-gate:
  status: pass
  waiver:
    by: human-reviewer
    reason: "oasdiff unavailable on runner; manual diff reviewed"
    expires_increment: "002"
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| `pass` with skipped checks unlisted | Document each SKIP in PR |
| Ignore flaky test | Fail closed until flake fixed or quarantined with ADR |
| Agent assumes intent | Ask or fail |

## Code-gate checklist

- [ ] Every gate in pipeline has status
- [ ] Fail reasons actionable
- [ ] Waivers rare and named

## `check.sh` coverage

If `check.sh` exits non-zero, code-gate **must** be `fail` unless waiver covers a specific step.

## `project-profile` behavior

Applies to all profiles; `llm.evals` budget exhaustion is **fail** for eval-gate when evals were required.
