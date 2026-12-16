# LLM application layer

Optional capability controlled by `project-profile.yaml` → `llm.enabled`. When false, the template keeps a **FakeLLMClient** so T0 tests pass without network.

## When to enable

Enable when the product needs model completion, structured extraction, RAG, or tool-using agents. Keep HTTP modules thin; put orchestration in services behind `app/core/llm`.

Prerequisites:

| Profile field | Purpose |
|---------------|---------|
| `llm.gateway` | `litellm` or `openai-sdk` adapter |
| `llm.vector_store` | `none`, `pgvector`, or `qdrant` for RAG |
| `llm.tracing` | `none`, `langfuse`, or `otel` |
| `llm.evals` | Golden tests, budget, manual runs |

## Layered architecture

```text
router → service → LLMClient (core/llm)
                 → repos (vectors, outbox)
                 → prompt loader (module/prompts)
```

**MUST** rules:

- No direct provider HTTP from modules (**llm-gateway-and-structured-output**).
- Prompts versioned on disk (**prompt-management**).
- Tools allowlisted and step-capped (**agents-and-tool-calling**, **llm-safety-and-cost**).
- Retrieval and citations for RAG (**rag-pipeline**).

## Cost and safety budgets

Runtime caps (per request / user) live in settings and are enforced before calls. Profile field `llm.evals.budget_usd` caps **eval scripts only** (`scripts/evals.sh`).

Logging **must** include: model id, token usage estimate, prompt version, request id. When tracing is on, emit spans/generations to Langfuse or OTel.

PII redaction and prompt-injection hardening are code-gate requirements when LLM is enabled.

## Testing without network

CI and `check.sh` use **FakeLLMClient** and JSON fixtures (**llm-testing-without-network**). Live APIs are for local dev or manual eval runs only.

## Evaluations

Golden data: `evals/<feature>/*.jsonl`. Metrics include schema match, regex, and optional LLM-as-judge with a checked-in rubric (**llm-evals**).

Default profile: `llm.evals.run_on: manual` — agents note in PR whether evals ran. Regression compares to a committed baseline; do not auto-run evals in T0.

## RAG and workers

Ingestion, embedding, and reindex run as background jobs (**async-and-background-work**). Vector choice:

| Store | Notes |
|-------|--------|
| `pgvector` | Same Postgres as app; migrations add vector columns |
| `qdrant` | External service; dev hostname in compose only |

## Skill index

| Concern | Skill |
|---------|--------|
| Gateway / JSON output | `llm-gateway-and-structured-output` |
| Prompt files | `prompt-management` |
| Retrieval | `rag-pipeline` |
| Evals | `llm-evals` |
| CI fakes | `llm-testing-without-network` |
| Safety / cost | `llm-safety-and-cost` |
| Agents / tools | `agents-and-tool-calling` |

## Gates summary

| Gate | LLM focus |
|------|-----------|
| T0 `check.sh` | No live LLM calls; fake client tests |
| code-gate | Injection, PII, limits, tool allowlist |
| acceptance-gate | Product flows with tracing samples |
| eval script | Budget, baseline regression (manual) |

## Disabling LLM

Set `llm.enabled: false`. Remove or guard LLM routes; keep fake client for shared code paths. Skills remain in the kit for future enablement.

## Related kit docs

- Architecture: [architecture-layers.md](architecture-layers.md)
- Quality: [quality-gates.md](quality-gates.md)
- Cloud agents: [cloud-environment.md](cloud-environment.md) (Launch model)
