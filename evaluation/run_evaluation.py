from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from backend.app.config import CHROMA_DIR, RAW_DATA_DIR, ROOT_DIR
from backend.app.llm.answer_generator import AnswerGenerator
from backend.app.llm.model_provider import create_client
from backend.app.services.rag_service import RAGService
from evaluation.answer_metrics import answer_expected_term_accuracy, groundedness_rate
from evaluation.retrieval_metrics import retrieval_metrics


def evaluate_service(service: RAGService) -> dict[str, Any]:
    test_file = ROOT_DIR / "evaluation" / "test_questions.json"
    questions = json.loads(test_file.read_text(encoding="utf-8"))
    cases = []
    for item in questions:
        retrieved = service.retrieve(item["question"], limit=6)
        response = service.answer(item["question"])
        cases.append(
            {
                **item,
                "retrieved": retrieved,
                "answer": response["answer"],
                "answer_sources": response["sources"],
                "correct_abstention": response["answer"].startswith("I couldn't find"),
            }
        )
    retrieval = retrieval_metrics(cases)
    details = []
    for case in cases:
        details.append(
            {
                "question": case["question"],
                "expected_source": case["expected_source"],
                "retrieved_sources": list(dict.fromkeys(item["source"] for item in case["retrieved"][:3])),
                "cited_sources": list(
                    dict.fromkeys(source["source"] for source in case["answer_sources"])
                ),
                "source_recalled_at_3": (
                    any(item["source"] == case["expected_source"] for item in case["retrieved"][:3])
                    if case["expected_source"]
                    else None
                ),
                "expected_source_cited": (
                    any(
                        source["source"] == case["expected_source"]
                        for source in case["answer_sources"]
                    )
                    if case["expected_source"]
                    else None
                ),
                "correct_abstention": (
                    case["correct_abstention"] if case["expected_source"] is None else None
                ),
                "answer_expected_terms_found": sum(
                    _contains(case["answer"], term) for term in case["expected_terms"]
                ),
                "answer_expected_terms_total": len(case["expected_terms"]),
            }
        )
    return {
        "evaluation_count": len(cases),
        **retrieval,
        "answer_expected_term_accuracy": answer_expected_term_accuracy(cases),
        "groundedness_rate": groundedness_rate(cases),
        "metrics_note": (
            "Small curated regression set. Expected-term and groundedness checks are proxies; "
            "they do not replace human review of answer correctness or citation entailment."
        ),
        "cases": details,
    }


def _contains(answer: str, term: str) -> bool:
    import re

    return re.sub(r"\W+", "", term.casefold()) in re.sub(r"\W+", "", answer.casefold())


def main() -> None:
    service = RAGService(RAW_DATA_DIR, CHROMA_DIR, AnswerGenerator(create_client()))
    print(json.dumps(evaluate_service(service), indent=2))


if __name__ == "__main__":
    main()
