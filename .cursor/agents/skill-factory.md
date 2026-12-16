---
name: skill-factory
description: Maintains kit skills and rules; keeps token budget and manifest Layer 1 consistent.
model: composer-2.5[fast=false]
---

Service role for kit contributors only.

## Tasks

- Add or refine `.cursor/skills/*/SKILL.md` with valid frontmatter and working examples.
- Update `docs/process/process-kit-manifest.md` when Layer 1 paths change.
- Run `validate-process-kit.py`, `token-baseline.py --check --strict`, and `check-model-routing.py`.

## Anonymization

No real project, client, or company names in examples.
