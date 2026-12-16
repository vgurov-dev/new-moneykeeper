---
name: llm-testing-without-network
description: "Use when testing LLM integration without live APIs; triggers include FakeLLMClient, JSON fixtures, retry/timeout tests, check.sh network-free policy, dependency override for LLM client."
---

# llm-testing-without-network

## When to use

All unit and integration tests in CI/T0. Template reference: `app/core/llm/client.py` `FakeLLMClient`.

## Rules

- **MUST** ensure `check.sh` never calls real LLM or embedding endpoints.
- **MUST** inject `FakeLLMClient` via dependency override or settings flag.
- **MUST** store canned responses in `tests/fixtures/llm/*.json` keyed by prompt hash or explicit fixture id.
- **MUST** test retry logic, timeout errors, and invalid JSON paths with controlled fakes.
- **MUST NOT** use `httpx` recording against production model URLs in CI.

## Fixture client

```python
@pytest.fixture
def llm_client():
    fixtures = {
        "prompt: summarize": '{"title":"example"}',
    }
    return FakeLLMClient(fixtures)

@pytest.fixture
def app(llm_client):
    app = create_app()
    app.dependency_overrides[get_llm_client] = lambda: llm_client
    return app
```

## Invalid JSON test

```python
client = FakeLLMClient({"bad": "not-json"})
with pytest.raises(ValidationError):
    await client.complete_json("bad", TitleSuggestion)
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Skip tests when `OPENAI_API_KEY` missing | Fake always available |
| VCR cassette with secrets | JSON fixtures only |
| Live eval in pytest | Separate **llm-evals** script |

## Code-gate checklist

- [ ] Network disabled or respx asserts no outbound LLM hosts
- [ ] Coverage on error branches

## `check.sh` coverage

Entire pytest suite must pass with fakes only.

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.enabled: true` | Tests still use fakes in CI |
| `llm.gateway` | Adapter unit tests mock transport layer |
