---
name: skill-factory
description: "Use when adding or restructuring kit skills and agents under .cursor/; triggers include new SKILL.md, process-kit-manifest, validate-process-kit.py, token-baseline, duplicate skill content."
---

# skill-factory

## When to use

Kit maintenance only (role `skill-factory` agent). Not for application feature work.

## Rules

- **MUST** create folder name identical to frontmatter `name` (`kebab-case`).
- **MUST** write a quoted `description` with **when** triggers (files, keywords), 1–2 sentences.
- **MUST** keep `SKILL.md` between 60–150 lines; move encyclopedic content to `reference.md`.
- **MUST** update `docs/process/process-kit-manifest.md` for new Layer 1 paths.
- **MUST** run `validate-process-kit.py`, `token-baseline.py --check --strict`, and `check-model-routing.py`.
- **MUST NOT** duplicate other skills — link by skill name.
- **MUST NOT** use real customer names in examples (neutral `example.com` only).

## Frontmatter template

```yaml
---
name: example-skill
description: "Use when …; triggers include file.py, keyword."
---
```

## Self-test

```bash
python3 scripts/ci/validate-process-kit.py --run-self-tests
python3 scripts/ci/validate-process-kit.py
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| `description: Kit skill: foo` | Actionable triggers |
| 300-line SKILL.md | Split to reference.md |
| Skill without manifest entry | Add manifest path |

## Code-gate checklist

- [ ] Manifest lists skill path
- [ ] No broken `.cursor/skills/<name>` references in docs
- [ ] Rules budget still ≤ 7500 tokens

## `check.sh` coverage

Kit repo root checks; application `check.sh` unchanged unless template scripts edited.

## `project-profile` behavior

LLM skills may be omitted from strict manifest optional paths when `llm.enabled: false` in validator — still ship them in the kit repo.

## Reviewer checklist

- [ ] Description matches folder name and trigger keywords
- [ ] Examples use neutral module names (`example` only)
- [ ] Linked skills exist under `.cursor/skills/`
