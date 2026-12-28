from __future__ import annotations

import logging
import re
import threading
import time
from collections import OrderedDict
from collections.abc import Callable
from pathlib import Path
from typing import Any

from backend.app.embeddings.embedder import LocalEmbedder
from backend.app.ingestion.chunker import DocumentChunk, chunk_pages
from backend.app.ingestion.document_loader import load_documents
from backend.app.llm.answer_generator import ABSTENTION, AnswerGenerator
from backend.app.retrieval.bm25_retriever import BM25Retriever
from backend.app.retrieval.hybrid_retriever import HybridRetriever
from backend.app.retrieval.vector_retriever import VectorRetriever
from backend.app.services.citation_service import attach_citations
from backend.app.services.memory_service import MemoryService
from backend.app.vectorstore.chroma_store import ChromaStore

logger = logging.getLogger(__name__)
PERSONAL_DATA_QUERY = re.compile(
    r"\b(?:my|mine|our)\b.{0,40}\b(?:balance|transactions?|statements?|account number|"
    r"account details|card status|loan status|credit score)\b",
    re.IGNORECASE,
)
PRICE_QUERY = re.compile(r"\b(?:price|pricing)\b", re.IGNORECASE)


class RAGService:
    def __init__(
        self,
        documents_directory: Path,
        chroma_directory: Path,
        answer_generator: AnswerGenerator,
        cache_size: int = 128,
        cache_ttl: int = 300,
    ):
        pages = load_documents(documents_directory)
        self.chunks: list[DocumentChunk] = chunk_pages(pages)
        if not self.chunks:
            raise ValueError(f"Documents in {documents_directory} contained no usable chunks")
        self.embedder = LocalEmbedder()
        self.store = ChromaStore(chroma_directory)
        self.store.replace(
            self.chunks,
            self.embedder.embed(
                [f"{chunk.title}\n{chunk.section}\n{chunk.text}" for chunk in self.chunks]
            ),
        )
        self.retriever = HybridRetriever(
            VectorRetriever(self.embedder, self.store),
            BM25Retriever(self.chunks),
        )
        self.memory = MemoryService()
        self.answer_generator = answer_generator
        self.cache_size = cache_size
        self.cache_ttl = cache_ttl
        self._cache: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()
        self._cache_lock = threading.Lock()
        self.document_pages = pages
        logger.info("Indexed %d documents into %d Chroma chunks", len({p.source for p in pages}), len(self.chunks))

    def retrieve(self, query: str, limit: int = 6) -> list[dict[str, Any]]:
        results = self.retriever.retrieve(query, limit=limit)
        for result in results:
            result["citation"] = (
                f"{result['title']} — {result['section']} (page {result['page']})"
            )
        return results

    def answer(
        self,
        query: str,
        history: list[dict[str, str]] | None = None,
        threshold: float = 0.06,
        on_token: Callable[[str], None] | None = None,
    ) -> dict[str, Any]:
        clean_query = query.strip()
        if not clean_query:
            raise ValueError("Question cannot be empty")
        if PERSONAL_DATA_QUERY.search(clean_query):
            logger.info("Abstained from a request for unavailable customer-specific data")
            return self._abstention_response()

        retrieval_query = self.memory.retrieval_query(clean_query, history or [])
        cache_key = f"{retrieval_query.casefold()}|{threshold}"
        now = time.monotonic()
        with self._cache_lock:
            cached = self._cache.get(cache_key)
            if cached and now - cached[0] < self.cache_ttl:
                self._cache.move_to_end(cache_key)
                if on_token:
                    on_token(cached[1]["answer"])
                return {**cached[1], "cached": True}
            if cached:
                del self._cache[cache_key]

        started = time.perf_counter()
        results = self.retrieve(retrieval_query)
        if results:
            minimum_relevance = max(threshold, results[0]["score"] * 0.45)
            results = [result for result in results if result["score"] >= minimum_relevance]
        retrieval_ms = (time.perf_counter() - started) * 1000
        confidence = results[0]["score"] if results else 0.0
        has_price_evidence = any(PRICE_QUERY.search(result["text"]) for result in results)
        if confidence < threshold or (
            PRICE_QUERY.search(retrieval_query) and not has_price_evidence
        ):
            answer, model, citations = ABSTENTION, "retrieval-abstention", []
            generation_ms = 0.0
        else:
            generation_started = time.perf_counter()
            answer, model = self.answer_generator.generate(
                retrieval_query,
                results,
                on_token=on_token,
            )
            generation_ms = (time.perf_counter() - generation_started) * 1000
            citations = attach_citations(results) if not answer.startswith(ABSTENTION) else []
        response = {
            "answer": answer,
            "sources": citations,
            "confidence": round(min(confidence * 2, 1), 3),
            "retrieval_ms": round(retrieval_ms, 2),
            "generation_ms": round(generation_ms, 2),
            "model": model,
            "cached": False,
        }
        with self._cache_lock:
            self._cache[cache_key] = (time.monotonic(), response)
            self._cache.move_to_end(cache_key)
            while len(self._cache) > self.cache_size:
                self._cache.popitem(last=False)
        logger.info("Answered query with %d citation(s) at confidence %.3f", len(citations), confidence)
        return response

    @staticmethod
    def _abstention_response() -> dict[str, Any]:
        return {
            "answer": ABSTENTION,
            "sources": [],
            "confidence": 0.0,
            "retrieval_ms": 0.0,
            "generation_ms": 0.0,
            "model": "retrieval-abstention",
            "cached": False,
        }

    def documents(self) -> list[dict[str, Any]]:
        grouped: dict[str, dict[str, Any]] = {}
        for page in self.document_pages:
            entry = grouped.setdefault(
                page.source,
                {"source": page.source, "title": page.title, "pages": set(), "chunks": 0},
            )
            entry["pages"].add(page.page)
        for chunk in self.chunks:
            grouped[chunk.source]["chunks"] += 1
        return [
            {
                "source": item["source"],
                "title": item["title"],
                "pages": len(item["pages"]),
                "chunks": item["chunks"],
            }
            for item in grouped.values()
        ]
