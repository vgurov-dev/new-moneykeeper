---
name: llm-safety-and-cost
description: "Use when hardening LLM features against prompt injection, tool abuse, PII leakage, and runaway cost; triggers include tool allowlists, token/USD limits, usage logs, Langfuse, OpenTelemetry."
---

# llm-safety-and-cost

## When to use

Any LLM-enabled route, agent loop, or RAG path. Required at code-gate when `llm.enabled: true`.

## Rules

- **MUST** separate **system** instructions from untrusted user content (delimiters + ordering); never concatenate unchecked user text into system role without sanitization policy.
- **MUST** **allowlist** tool names the model may call; reject unknown tools at executor.
- **MUST** redact or block **PII** before sending context to external models (regex + policy table).
- **MUST** enforce per-request and per-user **token** and **USD** budgets from settings.
- **MUST** log usage: model, tokens, cost estimate, prompt version, request id.
- **SHOULD** export traces to Langfuse or OTel when `llm.tracing` enabled.

## Tool allowlist

```python
ALLOWED_TOOLS = frozenset({"search_docs", "create_draft"})

def execute_tool(name: str, args: dict) -> dict:
    if name not in ALLOWED_TOOLS:
        raise Problem(status=403, title="Tool not allowed", detail=name)
    ...
```

## Budget check

```python
if usage.estimated_usd > settings.llm_max_usd_per_request:
    raise Problem(status=429, title="LLM budget exceeded")
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| User text in system prompt prefix | Structured messages + delimiters |
| Arbitrary SQL tool | Fixed repo methods only |
| No usage log | structlog + optional Langfuse |

## Code-gate checklist

- [ ] Injection test cases in pytest
- [ ] PII sample redacted in logs (test assertion)
- [ ] Cost cap tested with fake usage accumulator

## `check.sh` coverage

- pytest safety tests; no live spend
- **gitleaks** on prompt fixtures

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.evals.budget_usd` | Separate from runtime caps |
| `llm.tracing: langfuse` | Emit generations with user id hashed |
