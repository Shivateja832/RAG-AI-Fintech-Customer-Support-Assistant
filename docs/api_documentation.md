# API reference

The API uses JSON except for the streaming chat endpoint. Full OpenAPI documentation is available at `/docs` when the service is running.

## Health

`GET /api/health`

```json
{"status":"ok","documents":6,"chunks":895}
```

The exact chunk count is based on the current source extraction and chunking version.

## Chat

`POST /api/chat`

```json
{
  "query": "How long is the UPI cooling period after a PIN reset?",
  "history": []
}
```

`history` accepts at most 12 `{ "role": "user" | "assistant", "content": "..." }` messages. Query strings are limited to 2,000 characters and messages to 4,000 characters.

Response:

```json
{
  "answer": "According to the provided documents: ...",
  "sources": [
    {
      "source_id": "S1",
      "source": "sample_2.pdf",
      "title": "FinBase Payments, UPI & Refund Settlement SOP",
      "page": 1,
      "section": "Section 1: UPI Limits and 24-Hour Security Cooling Period",
      "citation": "FinBase Payments, UPI & Refund Settlement SOP — Section 1: ... (page 1)",
      "score": 0.42
    }
  ],
  "confidence": 0.84,
  "retrieval_ms": 8.2,
  "generation_ms": 0.3,
  "model": "extractive-local",
  "cached": false
}
```

For unsupported questions the answer clearly says it was not found and `sources` is empty.

`POST /api/chat/stream` accepts the same request. Server-Sent Events use `data: {"type":"token","text":"..."}` as generated, followed by `data: {"type":"metadata","response":{...}}` and `data: [DONE]`. OpenAI-compatible generation streams provider deltas; local extractive generation emits its completed answer in short text chunks. Failures after the stream begins are sent as `{"type":"error","message":"Answer generation failed"}`.

## Documents

`GET /api/documents` returns the indexed source documents and page/chunk counts.

## Evaluation

`GET /api/evaluation` executes the curated 27-question set (24 in-scope and 3 out-of-scope) and returns Recall@3, in-scope MRR, exact expected-source citation accuracy, expected-term accuracy, groundedness proxy, abstention accuracy, and per-case retrieval/citation details. Each in-scope case includes `expected_source_cited` and `cited_sources`.

## Analytics

`GET /api/analytics` returns aggregate chat count, average retrieval/generation latency and confidence, abstention count, feedback count, and mean rating. It does not return chat transcripts.

## Feedback

`POST /api/feedback`

```json
{"rating":5,"comment":"Helpful and cited."}
```

`rating` must be 1–5; the optional comment is limited to 1,000 characters. Response is `201 Created`.
