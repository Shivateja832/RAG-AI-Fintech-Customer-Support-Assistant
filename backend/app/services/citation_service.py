from __future__ import annotations

from typing import Any


def attach_citations(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    citations = []
    seen = set()
    for index, result in enumerate(results, start=1):
        key = (result["source"], result["page"], result["section"])
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            {
                "source_id": f"S{index}",
                "source": result["source"],
                "title": result["title"],
                "page": result["page"],
                "section": result["section"],
                "citation": f"{result['title']} — {result['section']} (page {result['page']})",
                "score": result["score"],
            }
        )
    return citations
