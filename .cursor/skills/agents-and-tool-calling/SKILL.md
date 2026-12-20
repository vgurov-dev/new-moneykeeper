---
name: agents-and-tool-calling
description: "Use when implementing multi-step LLM agents with tools; triggers include Pydantic tool schemas, step limits, idempotent tools, human-in-the-loop confirmation, side effects."
---

# agents-and-tool-calling

## When to use

Agentic flows on top of **llm-gateway-and-structured-output** where the model selects tools. Executor lives in application service layer.

## Rules

- **MUST** define each tool args/result as **Pydantic** models; generate JSON schema for the provider from them.
- **MUST** cap **max steps** per request (settings default e.g. 8); stop with problem+json when exceeded.
- **MUST** make tools with side effects **idempotent** (idempotency key) or require **human-in-the-loop** confirmation token.
- **MUST** allowlist tools in executor per **llm-safety-and-cost**.
- **MUST NOT** expose raw SQL or shell tools.
- **MUST** log each step: tool name, args hash, latency, outcome.

## Tool schema

```python
class SearchDocsArgs(BaseModel):
    query: str = Field(max_length=500)

class SearchDocsResult(BaseModel):
    hits: list[str]

async def tool_search_docs(args: SearchDocsArgs) -> SearchDocsResult:
    ...
```

## Agent loop (sketch)

```python
for step in range(settings.llm_max_agent_steps):
    action = await client.next_action(messages, tools=TOOL_SCHEMAS)
    if action.kind == "final":
        return action.answer
    result = await run_tool(action.tool, action.args)
    messages.append(tool_result_message(result))
raise Problem(status=500, title="Agent step limit exceeded")
```

## Human confirmation

```python
if tool_spec.requires_confirmation:
    if not ctx.confirmation_token_valid(args.token):
        raise Problem(status=428, title="Confirmation required")
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Unbounded loop until success | Hard step cap |
| `delete_*` without confirm | HITL or dry-run mode |
| Mutable global in tool | Inject deps per call |

## Code-gate checklist

- [ ] Step limit tested
- [ ] Idempotency replay test for write tools
- [ ] Unknown tool returns 403

## `check.sh` coverage

- Fake LLM returning scripted tool calls; executor tests only

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `llm.enabled: false` | Agent endpoints disabled |
| `workers.kind` | Long-running agents should checkpoint via queue |
