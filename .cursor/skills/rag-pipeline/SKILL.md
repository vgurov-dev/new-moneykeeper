---
name: rag-pipeline
description: "Use when building retrieval-augmented generation: chunking, embeddings, pgvector or Qdrant, hybrid search, citations, background reindex; triggers include vector_store profile, embed jobs, cite sources in responses."
---

# rag-pipeline

## When to use

`llm.enabled: true` and `llm.vector_store` is `pgvector` or `qdrant`. Ingestion and query live in dedicated module services, not routers.

## Rules

- **MUST** chunk documents with stable policy (size, overlap, metadata) recorded in module spec.
- **MUST** store embeddings in the configured vector store; **MUST** keep source document id and chunk offset for citations.
- **SHOULD** implement **hybrid search** (BM25 or trigram + vector) when keyword match matters.
- **MUST** return **citations** (title, source id, snippet) alongside LLM answers exposed to clients.
- **MUST** reindex via **async-and-background-work** workers, not HTTP request thread.
- **MUST NOT** send retrieved PII to models without redaction per **llm-safety-and-cost**.

## Chunk record

```python
class Chunk(BaseModel):
    id: UUID
    document_id: UUID
    text: str
    embedding: list[float]
    metadata: dict[str, str]
```

## Query flow

```python
async def answer(self, question: str) -> Answer:
    chunks = await self._repo.hybrid_search(question, limit=8)
    prompt = render_prompt("v1", "answer", context=chunks, question=question)
    result = await self._llm.complete_json(prompt, AnswerOut)
    return result.with_citations(chunks)
```

## Anti-patterns

| Bad | Fix |
|-----|-----|
| Embed whole PDF per request | Background ingest + stored chunks |
| Vector-only for SKU codes | Hybrid + metadata filter |
| No citation in API response | `sources[]` on `AnswerOut` |

## Code-gate checklist

- [ ] Reindex idempotent
- [ ] Deletion tombstones chunks
- [ ] Eval set covers retrieval hit rate (**llm-evals**)

## `check.sh` coverage

- Tests use fake embedding client and in-memory vector fake
- No call to embedding API in CI

## `project-profile` behavior

| Setting | Effect |
|---------|--------|
| `vector_store: none` | Skill N/A; disable RAG routes |
| `vector_store: pgvector` | Migrations add vector column + index |
| `workers.kind` | Ingest/reindex jobs require queue |
