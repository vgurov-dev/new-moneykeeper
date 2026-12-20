---
name: prompt-management
description: "Use when authoring or versioning LLM prompts; triggers include app/modules/*/prompts/, Jinja templates, .txt prompts, prompt version in traces, avoiding f-string prompts in business code."
---

# prompt-management

## When to use

LLM features with non-trivial system/user prompts. Store assets under `app/modules/<feature>/prompts/`.

## Rules

- **MUST** store prompts as versioned files (`v1/system.jinja`, `v1/user.jinja` or `summarize.v2.txt`).
- **MUST** load templates via a small loader function; pass variables as explicit dict context.
- **MUST** log **prompt version/id** on every LLM call (structlog + tracing).
- **MUST NOT** assemble prompts with f-strings or concatenation in `service.py` business logic.
- **MUST NOT** embed secrets in prompt files; inject via settings at render time.

## Loader

```python
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape

def render_prompt(version: str, name: str, **ctx: object) -> str:
    env = Environment(
        loader=FileSystemLoader(Path(__file__).parent / "prompts" / version),
        autoescape=select_autoescape(),
    )
    return env.get_template(f"{name}.jinja").render(**ctx)
```

## Trace field

```python
log.info("llm_call", prompt_version="v1", prompt_name="summarize", model=model)
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Giant string in Python | `prompts/v1/foo.jinja` |
| Edit prompt without version bump | New folder `v2` |
| Untracked A/B in code branch | Version in file path + feature flag |

## Code-gate checklist

- [ ] Prompt diff reviewable separately from code
- [ ] Version appears in Langfuse/OTel when tracing on

## `check.sh` coverage

- Unit tests assert rendered prompt contains expected neutral placeholders
- **llm-testing-without-network** uses fixture prompts

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.enabled: false` | Prompt files may remain; no runtime render in prod path |
| `llm.evals` | Golden tests pin `prompt_version` |
