# Model routing

Agent default models are defined in [model-routing.yaml](model-routing.yaml). The active preset is `cloud-pro-lean` unless `docs/process/config.yaml` or project policy overrides it.

## Presets

| Preset | Use when |
|--------|----------|
| `cloud-pro-lean` | Default; faster implementation roles |
| `cloud-pro-balanced` | Heavier reasoning on orchestrator and backend-dev |

## Model values

Frontmatter `model:` is `inherit` or a Cursor model id with parameters in brackets. Kit forms: `grok-4.7[reasoning_effort=high,fast=false]` (grok-4.7 takes `reasoning_effort`, grok-4.6 takes `effort`) and `composer-2.5[fast=false]`.

- **Fast off, explicitly.** A bare `grok-4.7` or `composer-2.5` runs the model's Fast variant (billed 2x). `check-model-routing.py` fails on a bare `grok-*` / `composer-*` id and on `fast=true`, in role files and in every preset.
- **A typo is a silent fallback.** An unknown key or a variant suffix in the id (`grok-4.7-high[fast=false]`, `[fats=false]`) is not recognized and the role runs on the parent model. The check fails on unknown keys, on `-fast`/`-max`/`-high`/`-low` suffixes next to brackets, and on the other version's key name. Source of the forms: https://forum.cursor.com/t/subagent-model-frontmatter-ignores-reasoning-effort-grok-4-6-always-runs-high/178268.
- **Launch subagents by name, without `model`.** A `model` passed at launch overrides the role file, `fast=false` included.
- **Run shell commands in the foreground.** When a background command of a subagent finishes, the automatic follow-up turn runs on the default (Fast) variant. Background is allowed only for a long-lived dev server the task explicitly requires.
- Claude: the `fast` parameter exists only on `claude-opus-5-5`, `claude-opus-5`, `claude-opus-4-7` and `claude-fable-5-2`; those need `fast=false` (`claude-opus-5-5[fast=false]`). It does not exist on `claude-sonnet-5-5`, `claude-sonnet-5`, `claude-sonnet-4-6`, `claude-haiku-5-5`, `claude-haiku-4-5`, `claude-opus-4-8`, `claude-opus-4-6`, `claude-opus-4-5`, `claude-fable-5-1` and `claude-fable-5`: never write `fast` there, an unknown key silently falls back to the parent model. Effort key: `effort` on opus-5-5, opus-5, opus-4-7, fable-5-2; `reasoning_effort` on sonnet-5-5 and haiku-5-5. `check-model-routing.py` enforces all of this.
- Other models are written as the Cursor model list names them.

## Validation

```bash
python3 scripts/ci/check-model-routing.py
python3 scripts/ci/check-model-routing.py --apply  # rewrite agent frontmatter models
```

Each `.cursor/agents/<name>.md` must include YAML frontmatter with `name` and `model` matching the preset. `--apply` rewrites only the `model:` line. Self-tests: `python3 -m unittest discover scripts/ci/tests`.
