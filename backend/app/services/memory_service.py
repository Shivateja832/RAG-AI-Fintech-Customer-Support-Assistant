from __future__ import annotations

from backend.app.retrieval.query_rewriter import rewrite_query


class MemoryService:
    def retrieval_query(self, query: str, history: list[dict[str, str]]) -> str:
        return rewrite_query(query, history[-6:])
