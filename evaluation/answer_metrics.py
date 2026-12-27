from __future__ import annotations

import re
from typing import Any

from backend.app.retrieval.bm25_retriever import tokenize


def _normalize(text: str) -> str:
    return re.sub(r"\W+", "", text.casefold())


def answer_expected_term_accuracy(cases: list[dict[str, Any]]) -> float:
    answerable = [case for case in cases if case["expected_terms"]]
    correct = sum(
        all(_normalize(term) in _normalize(case["answer"]) for term in case["expected_terms"])
        for case in answerable
    )
    return round(correct / max(len(answerable), 1), 3)


def groundedness_rate(cases: list[dict[str, Any]]) -> float:
    grounded = []
    for case in cases:
        if case["answer"].startswith("I couldn't find"):
            grounded.append(not case["expected_source"])
            continue
        answer_terms = set(tokenize(re.sub(r"(?i)^according to the provided documents:\s*", "", case["answer"])))
        context_terms = set().union(
            *(set(tokenize(source["text"])) for source in case["retrieved"])
        ) if case["retrieved"] else set()
        grounded.append(answer_terms <= context_terms)
    return round(sum(grounded) / max(len(grounded), 1), 3)
