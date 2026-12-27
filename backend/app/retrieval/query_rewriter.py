from __future__ import annotations

from backend.app.retrieval.bm25_retriever import tokenize


def rewrite_query(query: str, history: list[dict[str, str]] | None) -> str:
    clean_query = query.strip()
    if not history or len(tokenize(clean_query)) > 5:
        return clean_query
    previous_question = next(
        (
            item.get("content", "").strip()
            for item in reversed(history[-6:])
            if item.get("role") == "user" and item.get("content", "").strip()
        ),
        "",
    )
    return f"{previous_question} {clean_query}".strip()
