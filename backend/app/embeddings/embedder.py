from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer


class LocalEmbedder:
    """Fixed-width local embeddings; no model download or hosted embedding API."""

    def __init__(self, features_per_channel: int = 256):
        self.word_vectorizer = HashingVectorizer(
            n_features=features_per_channel,
            ngram_range=(1, 2),
            alternate_sign=False,
            norm="l2",
            stop_words="english",
        )
        self.char_vectorizer = HashingVectorizer(
            analyzer="char_wb",
            n_features=features_per_channel,
            ngram_range=(3, 5),
            alternate_sign=False,
            norm="l2",
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        word_vectors = self.word_vectorizer.transform(texts).toarray()
        char_vectors = self.char_vectorizer.transform(texts).toarray()
        vectors = np.concatenate((word_vectors * 0.7, char_vectors * 0.3), axis=1)
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        vectors = np.divide(vectors, norms, out=np.zeros_like(vectors), where=norms != 0)
        return vectors.astype(np.float32).tolist()
