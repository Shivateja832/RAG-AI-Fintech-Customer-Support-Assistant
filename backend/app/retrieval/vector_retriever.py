from __future__ import annotations

from backend.app.embeddings.embedder import LocalEmbedder
from backend.app.vectorstore.chroma_store import ChromaStore


class VectorRetriever:
    def __init__(self, embedder: LocalEmbedder, store: ChromaStore):
        self.embedder = embedder
        self.store = store

    def retrieve(self, query: str, limit: int = 8) -> list[dict]:
        embedding = self.embedder.embed([query])[0]
        return self.store.query(embedding, limit)
