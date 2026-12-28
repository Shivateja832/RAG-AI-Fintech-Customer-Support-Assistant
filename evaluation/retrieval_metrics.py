from __future__ import annotations

from typing import Any


def retrieval_metrics(cases: list[dict[str, Any]]) -> dict[str, float]:
    relevant = [case for case in cases if case["expected_source"]]
    recall_hits = 0
    reciprocal_ranks = []
    citation_hits = 0
    for case in relevant:
        results = case["retrieved"][:3]
        ranks = [
            rank
            for rank, result in enumerate(results, start=1)
            if result["source"] == case["expected_source"]
        ]
        found = bool(ranks)
        recall_hits += int(found)
        reciprocal_ranks.append(1 / ranks[0] if ranks else 0)
        cited_sources = {source.get("source") for source in case.get("answer_sources", [])}
        citation_hits += int(case["expected_source"] in cited_sources)
    out_of_scope = [case for case in cases if not case["expected_source"]]
    correct_abstentions = sum(case["correct_abstention"] for case in out_of_scope)
    return {
        "in_scope_case_count": len(relevant),
        "out_of_scope_case_count": len(out_of_scope),
        "retrieval_recall_at_3": round(recall_hits / max(len(relevant), 1), 3),
        "mean_reciprocal_rank": round(
            sum(reciprocal_ranks) / max(len(relevant), 1), 3
        ),
        "citation_source_accuracy": round(citation_hits / max(len(relevant), 1), 3),
        "out_of_scope_abstention_accuracy": round(
            correct_abstentions / max(len(out_of_scope), 1), 3
        ),
    }
