---
name: change-integration
description: "Use when opening or finalizing a PR, rebasing on base, or handing off cloud agent work; triggers include pull request body, verdicts.yaml, ADR links, check.sh summary, gate outcomes."
---

# change-integration

## When to use

End of an increment: before pushing the final branch and opening/updating the PR. Pair with **git-branch-handoff-preflight**.

## Rules

- **MUST** rebase or merge latest `origin/<base>` before the final push.
- **MUST** include in the PR body: profile gate summary, `scripts/check.sh` result, gate verdicts, ADR links, OpenAPI delta note.
- **MUST** list intentional breaking API changes and point to `delta.yaml`.
- **MUST NOT** merge unless a human explicitly requests (cloud agents).
- **MUST NOT** force-push shared branches unless policy allows (kit forbids for agents).

## PR body template

```markdown
## Summary
- …

## Profile gates
- coverage_min: 80 — pass
- openapi_snapshot: pass (+ oasdiff SKIP|pass)

## check.sh
(paste final lines or attach log)

## Verdicts
- templates/module/increments/001/verdicts.yaml — code-gate: pass

## ADRs
- docs/adr/0001-example.md

## OpenAPI
- No breaking changes | breaking: true — see delta.yaml
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Green local but stale base | Fetch + rebase + re-run check |
| Verdict missing for failed gate | **gate-fail-closed** |
| PR without OpenAPI note on HTTP change | Link snapshot diff |

## Code-gate checklist

- [ ] All verdict files committed for the increment
- [ ] Integration role (human or acceptance-gate) has artifacts listed

## `check.sh` coverage

Final integration proof is the full green `check.sh` log attached to PR.

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.evals.run_on: manual` | PR notes eval not run unless human triggered |
| Custom `gates.*` | Document non-default thresholds in PR |
