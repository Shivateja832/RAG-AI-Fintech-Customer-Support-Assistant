from __future__ import annotations

from backend.app.retrieval.bm25_retriever import BM25Retriever
from backend.app.retrieval.reranker import rerank
from backend.app.retrieval.vector_retriever import VectorRetriever


class HybridRetriever:
    def __init__(self, vector_retriever: VectorRetriever, bm25_retriever: BM25Retriever):
        self.vector_retriever = vector_retriever
        self.bm25_retriever = bm25_retriever

    def retrieve(self, query: str, limit: int = 6) -> list[dict]:
        if not query.strip():
            return []
        dense = self.vector_retriever.retrieve(query, limit=limit * 4)
        lexical = self.bm25_retriever.retrieve(query, limit=limit * 4)
        merged: dict[str, dict] = {}
        for result in dense:
            merged[result["chunk_id"]] = {**result, "bm25_score": 0.0}
        for result in lexical:
            if result["chunk_id"] in merged:
                merged[result["chunk_id"]]["bm25_score"] = result["bm25_score"]
            else:
                merged[result["chunk_id"]] = {**result, "dense_score": 0.0}
        return rerank(query, list(merged.values()), limit=limit)
