---
name: llm-gateway-and-structured-output
description: "Use when calling external LLMs or parsing structured model output; triggers include app/core/llm/client.py, LiteLLM, OpenAI SDK, Pydantic parse retry, timeouts, fallback, SSE, prompt hash cache."
---

# llm-gateway-and-structured-output

## When to use

Only when `llm.enabled: true`. All provider traffic goes through `app/core/llm/client.py` — never ad-hoc `httpx` to model hosts from modules.

## Rules

- **MUST** use the shared `LLMClient` protocol; select implementation from settings (`gateway: litellm | openai-sdk`).
- **MUST** parse structured output with Pydantic `model_validate_json` and bounded **retry** on schema failures.
- **MUST** set connect/read timeouts and exponential backoff on transient errors.
- **MUST** support optional **fallback model** list in settings when primary fails rate limits.
- **MUST** implement **SSE streaming** paths behind the same client when routes stream tokens.
- **MAY** cache responses by `(model, prompt_hash, schema_name)` when safe (no user secrets in key).
- **MUST NOT** call providers from tests or `check.sh`; use **llm-testing-without-network**.

## Structured call

```python
from pydantic import BaseModel

class TitleSuggestion(BaseModel):
    title: str

async def suggest_title(client: LLMClient, prompt: str) -> TitleSuggestion:
    return await client.complete_json(prompt, TitleSuggestion)
```

## Retry wrapper (sketch)

```python
for attempt in range(3):
    try:
        raw = await self._raw_complete(prompt, timeout=30)
        return model.model_validate_json(raw)
    except ValidationError:
        if attempt == 2:
            raise
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| `openai.ChatCompletion` in router | Inject `get_llm_client()` |
| Infinite retry on 401 | Fail fast; check `SecretStr` key |
| Cache includes full user PII | Hash redacted prompt only |

## Code-gate checklist

- [ ] Timeouts configured per environment
- [ ] Fallback documented in module spec
- [ ] Streaming endpoints cancel on client disconnect

## `check.sh` coverage

- **pytest** with `FakeLLMClient` only (T0)
- No network egress to model APIs

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.enabled: false` | `get_llm_client()` returns fake; routes should 404 or degrade |
| `llm.gateway` | Pick LiteLLM vs OpenAI SDK adapter |
| `llm.tracing` | Emit spans around `complete_json` / stream |
