from __future__ import annotations

from backend.app.retrieval.bm25_retriever import tokenize

MINIMUM_TERMS = {"minimum", "min", "least", "lowest", "smallest"}
MAXIMUM_TERMS = {"maximum", "max", "most", "highest", "largest"}


def rerank(query: str, candidates: list[dict], limit: int = 6) -> list[dict]:
    query_terms = set(tokenize(query))
    ranked = []
    for candidate in candidates:
        document_terms = set(tokenize(candidate["text"]))
        overlap = len(query_terms & document_terms) / max(len(query_terms), 1)
        score = 0.7 * candidate.get("dense_score", 0) + 0.3 * candidate.get("bm25_score", 0)
        score = 0.85 * score + 0.15 * overlap
        if (
            query_terms & MINIMUM_TERMS
            and document_terms & MAXIMUM_TERMS
            and not document_terms & MINIMUM_TERMS
        ) or (
            query_terms & MAXIMUM_TERMS
            and document_terms & MINIMUM_TERMS
            and not document_terms & MAXIMUM_TERMS
        ):
            score *= 0.55
        ranked.append(({**candidate, "score": round(score, 4)}, score))
    ranked.sort(key=lambda item: item[1], reverse=True)

    selected: list[dict] = []
    for candidate, _ in ranked:
        tokens = set(tokenize(candidate["text"]))
        duplicate = any(
            candidate["source"] == prior["source"]
            and len(tokens & set(tokenize(prior["text"])))
            / max(len(tokens | set(tokenize(prior["text"]))), 1)
            > 0.82
            for prior in selected
        )
        if duplicate:
            continue
        selected.append(candidate)
        if len(selected) >= max(limit, 1):
            break
    return selected
