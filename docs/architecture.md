# FinAssist AI architecture

```text
data/raw/*.pdf
  -> PyPDF page extraction
  -> whitespace and table-of-contents cleanup
  -> section-aware text chunks (1,200 chars; 160 chars overlap)
  -> 512-dimensional deterministic word/character hashing vectors
  -> Chroma persistent cosine search + local BM25
  -> weighted hybrid merge + query-term reranker
  -> relevance threshold and conversational query rewrite
  -> local extractive answer or optional OpenAI-compatible chat completion
  -> citations (document, section, page)
```

## Component responsibilities

- `backend/app/ingestion`: loads PDF/TXT/Markdown pages, normalizes extracted text, and preserves page/section metadata on chunks.
- `backend/app/embeddings`: constructs local fixed-width embeddings with scikit-learn hashing vectorizers. It does not download a model or call an external embedding service.
- `backend/app/vectorstore`: stores chunk text, metadata, and vectors in a persistent Chroma collection.
- `backend/app/retrieval`: combines vector search and BM25 rankings over the indexed content, reranks lexical matches, and contextualizes short follow-up queries.
- `backend/app/llm`: defines the context-only prompt, optional OpenAI-compatible provider, and deterministic extractive local answer generator.
- `backend/app/services`: orchestrates indexing/retrieval/generation, short-term conversation context, response caching, and citation construction.
- `backend/app/database`: stores aggregate request timing/confidence/abstention data and optional answer feedback in SQLite. Chat content and history are not written to the database.
- `backend/app/api`: exposes the application using FastAPI routers.
- `frontend/src`: React chat, streaming transport, source references, feedback actions, and the evaluation view.

## Storage and deployment

Source files remain in `data/raw`; the evaluation set is in `evaluation/test_questions.json`. Chroma and SQLite persist under `backend/storage/` unless environment overrides are provided. The Docker Compose configuration mounts this directory so local container restarts retain indexed data and feedback. Render's default container filesystem is ephemeral; use a persistent disk if you need to retain Chroma and SQLite across redeploys.

## Grounding and privacy

The retriever gates low-confidence results. Requests for customer-specific account data and unsupported live prices abstain rather than infer customer records or real-time values. The no-key mode only selects sentences from retrieved passages. Configured LLM answers receive only the retrieved context and are instructed to cite it, avoid source instructions, and abstain when unsupported. Source symbols extracted as `■` are not guessed or rewritten. The app does not access customer records or perform transactions.

The local hashing vectorizer is deterministic feature generation, not a trained embedding model. No language-model fine-tuning is performed; the knowledge base is indexed for retrieval.
