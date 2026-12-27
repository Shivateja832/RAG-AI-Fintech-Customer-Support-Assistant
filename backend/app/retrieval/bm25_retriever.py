from __future__ import annotations

import math
import re
from collections import Counter

from backend.app.ingestion.chunker import DocumentChunk

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does",
    "for", "from", "how", "i", "in", "is", "it", "my", "of", "on", "or",
    "the", "to", "was", "what", "when", "where", "which", "with", "you",
}


def tokenize(text: str) -> list[str]:
    return [
        token.lower()
        for token in re.findall(r"[\w₹]+", text, flags=re.UNICODE)
        if len(token) > 1 and token.lower() not in STOP_WORDS
    ]


class BM25Retriever:
    def __init__(self, chunks: list[DocumentChunk], k1: float = 1.5, b: float = 0.75):
        if not chunks:
            raise ValueError("BM25 index requires at least one chunk")
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self.tokens = [tokenize(f"{chunk.title} {chunk.section} {chunk.text}") for chunk in chunks]
        self.lengths = [len(document) for document in self.tokens]
        self.average_length = sum(self.lengths) / len(self.lengths)
        document_frequency: Counter[str] = Counter()
        for document in self.tokens:
            document_frequency.update(set(document))
        self.idf = {
            token: math.log(1 + (len(chunks) - frequency + 0.5) / (frequency + 0.5))
            for token, frequency in document_frequency.items()
        }

    def retrieve(self, query: str, limit: int = 8) -> list[dict]:
        query_terms = set(tokenize(query))
        if not query_terms:
            return []
        scored = []
        for index, tokens in enumerate(self.tokens):
            frequencies = Counter(tokens)
            score = 0.0
            for term in query_terms:
                frequency = frequencies[term]
                if not frequency:
                    continue
                denominator = frequency + self.k1 * (
                    1 - self.b + self.b * self.lengths[index] / max(self.average_length, 1)
                )
                score += self.idf.get(term, 0.0) * frequency * (self.k1 + 1) / denominator
            if score:
                chunk = self.chunks[index]
                scored.append((score, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        maximum = scored[0][0] if scored else 0
        return [
            {
                **chunk.__dict__,
                "bm25_score": score / maximum if maximum else 0.0,
            }
            for score, chunk in scored[:limit]
        ]
