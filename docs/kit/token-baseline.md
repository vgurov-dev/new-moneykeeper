# Token baseline for always-on rules

Cursor loads `.cursor/rules/*.mdc` on every turn. Long rules burn context and dilute focus. Skills are **not** always-on; keep procedural depth in skills instead.

## Budget file

`docs/process/token-budget.json`:

```json
{
  "always_on_rules_max_tokens": 7500
}
```

## Measure

```bash
python3 scripts/ci/token-baseline.py --check --strict
```

Implementation: deterministic heuristic (~4 characters per token) over rule bodies (frontmatter excluded). Suitable for CI drift detection.

## When budget fails

1. Move examples and long checklists into the relevant **skill** under `.cursor/skills/`.
2. Shorten duplicate guidance already covered in `docs/kit/`.
3. Re-run `--check --strict`.
4. If the cap must rise, update `token-budget.json` with ADR and regenerated baseline in the same PR.

Do **not** stuff skill content into rules to make skills "always on."

## Writing guidelines for rules

Rules `.mdc` files should state **non-negotiables** in few lines:

- MUST / MUST NOT
- Pointer to skill name for detail
- Gate references

## Writing guidelines for skills

Skills carry:

- Triggers in YAML `description` (discovery)
- 60–150 lines in `SKILL.md`
- `reference.md` for long tables

See **skill-factory**.

## Relation to agents

Agent files (`.cursor/agents/*.md`) are not counted in token baseline but must stay lean; models come from routing yaml.

## Kit maintenance checklist

- [ ] `token-baseline.py --check --strict` in PR validation
- [ ] No new always-on rule without measuring delta
- [ ] Expanded guidance landed in skills/docs, not rules

## CI integration

The kit workflow runs `token-baseline.py --check --strict` alongside `validate-process-kit.py`. A failure blocks merge the same way as a failing unit test — fix by shrinking rules, not by disabling the script.
