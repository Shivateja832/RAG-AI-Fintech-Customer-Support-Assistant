from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb

from backend.app.ingestion.chunker import DocumentChunk, chunk_metadata


class ChromaStore:
    def __init__(self, persist_directory: Path, collection_name: str = "finbase_knowledge"):
        persist_directory.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(persist_directory))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def replace(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Each document chunk must have exactly one embedding")
        existing_ids = self.collection.get(include=["metadatas"])["ids"]
        if existing_ids:
            self.collection.delete(ids=existing_ids)
        for start in range(0, len(chunks), 128):
            batch = chunks[start : start + 128]
            self.collection.add(
                ids=[chunk.chunk_id for chunk in batch],
                documents=[chunk.text for chunk in batch],
                metadatas=[chunk_metadata(chunk) for chunk in batch],
                embeddings=embeddings[start : start + len(batch)],
            )

    def query(self, embedding: list[float], limit: int) -> list[dict[str, Any]]:
        if self.collection.count() == 0:
            return []
        response = self.collection.query(
            query_embeddings=[embedding],
            n_results=min(max(limit, 1), self.collection.count()),
            include=["documents", "metadatas", "distances"],
        )
        documents = response["documents"][0] or []
        metadatas = response["metadatas"][0] or []
        distances = response["distances"][0] or []
        return [
            {
                **metadata,
                "text": document,
                "dense_score": max(0.0, 1.0 - float(distance)),
            }
            for document, metadata, distance in zip(documents, metadatas, distances)
        ]

    def count(self) -> int:
        return self.collection.count()
