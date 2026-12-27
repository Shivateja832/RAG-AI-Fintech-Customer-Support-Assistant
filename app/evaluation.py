from __future__ import annotations

import re
from typing import Any

from app.rag import RagEngine, _terms

EVALUATION_SET = [
    {
        "question": "What is the minimum fixed deposit amount?",
        "expected_source": "sample_1.pdf",
        "expected_terms": ["1,000"],
    },
    {
        "question": "How long is the cooling period after resetting a UPI PIN?",
        "expected_source": "sample_2.pdf",
        "expected_terms": ["24 hours"],
    },
    {
        "question": "What cashback does the FinBase Neo credit card provide?",
        "expected_source": "sample_3.pdf",
        "expected_terms": ["1.0%", "cashback"],
    },
    {
        "question": "Does the digital savings account require a minimum balance?",
        "expected_source": "sample_4.pdf",
        "expected_terms": ["zero-balance", "MAB"],
    },
    {
        "question": "What minimum age is required for borrowers to apply for a personal loan?",
        "expected_source": "sample_5.pdf",
        "expected_terms": ["21 years"],
    },
    {
        "question": "How long does minimum KYC remain valid?",
        "expected_source": "sample_6.pdf",
        "expected_terms": ["12 months"],
    },
    {
        "question": "How do I dispute an unauthorized UPI payment?",
        "expected_source": "sample_2.pdf",
        "expected_terms": ["dispute"],
    },
    {
        "question": "What Officially Valid Documents are accepted for KYC?",
        "expected_source": "sample_6.pdf",
        "expected_terms": ["Aadhaar Card", "PAN Card"],
    },
    {
        "question": "What is the FinBase Neo late payment fee for a balance between 501 and 5,000?",
        "expected_source": "sample_3.pdf",
        "expected_terms": ["400 + GST"],
    },
    {
        "question": "Can a personal loan be foreclosed within the first six months?",
        "expected_source": "sample_5.pdf",
        "expected_terms": ["not permitted", "6 months"],
    },
    {
        "question": "Are NEFT and RTGS transfers limited for full-KYC savings accounts?",
        "expected_source": "sample_4.pdf",
        "expected_terms": ["no upper limit"],
    },
    {
        "question": "What is the weather forecast for Mars?",
        "expected_source": None,
        "expected_terms": [],
    },
]


def evaluate(engine: RagEngine) -> dict[str, Any]:
    recall_hits = 0
    reciprocal_ranks: list[float] = []
    citation_hits = 0
    answer_term_hits = 0
    grounded_answers = 0
    details: list[dict[str, Any]] = []
    relevant_questions = 0

    for item in EVALUATION_SET:
        results = engine.retrieve(item["question"], limit=6)
        top_three = results[:3]
        expected_source = item["expected_source"]
        expected_terms = item["expected_terms"]
        if expected_source:
            relevant_questions += 1
            ranks = [
                rank
                for rank, result in enumerate(top_three, start=1)
                if result["source"] == expected_source
            ]
            found = bool(ranks)
            recall_hits += int(found)
            reciprocal_ranks.append(1 / ranks[0] if ranks else 0)
            citation_hits += int(found and bool(results[0]["citation"]))
        else:
            found = not results or results[0]["score"] < 0.06
            reciprocal_ranks.append(float(found))

        answer = (
            engine._extractive_answer(item["question"], results)
            if results and results[0]["score"] >= 0.06
            else "I couldn't find this information in the provided knowledge base."
        )
        normalized_answer = re.sub(r"\W+", "", answer.casefold())
        expected_matches = sum(
            1
            for term in expected_terms
            if re.sub(r"\W+", "", term.casefold()) in normalized_answer
        )
        if expected_terms:
            answer_term_hits += int(expected_matches == len(expected_terms))
        context_terms = set().union(*(_terms(result["text"]) for result in results)) if results else set()
        answer_content_terms = _terms(
            re.sub(r"(?i)^according to the provided documents:\s*", "", answer)
        )
        is_abstention = answer.startswith("I couldn't find")
        grounded_answers += int(
            (is_abstention and expected_source is None) or answer_content_terms <= context_terms
        )
        case = {
            "question": item["question"],
            "expected_source": expected_source,
            "retrieved_sources": list(dict.fromkeys(r["source"] for r in top_three)),
            "source_recalled_at_3": found if expected_source else None,
            "correct_abstention": found if expected_source is None else None,
            "answer_expected_terms_found": expected_matches,
            "answer_expected_terms_total": len(expected_terms),
        }
        details.append(case)

    count = len(EVALUATION_SET)
    return {
        "evaluation_count": count,
        "retrieval_recall_at_3": round(recall_hits / max(relevant_questions, 1), 3),
        "mean_reciprocal_rank": round(sum(reciprocal_ranks) / count, 3),
        "citation_source_accuracy": round(citation_hits / max(relevant_questions, 1), 3),
        "answer_expected_term_accuracy": round(
            answer_term_hits / max(sum(bool(item["expected_terms"]) for item in EVALUATION_SET), 1),
            3,
        ),
        "groundedness_rate": round(grounded_answers / count, 3),
        "metrics_note": (
            "Small curated regression set. Expected-term and groundedness checks are proxies; "
            "they do not replace human review of answer correctness or citation entailment."
        ),
        "cases": details,
    }
