from evaluation.retrieval_metrics import retrieval_metrics


def test_citation_accuracy_requires_expected_source_in_answer_citations():
    metrics = retrieval_metrics(
        [
            {
                "expected_source": "sample_1.pdf",
                "retrieved": [
                    {"source": "sample_1.pdf", "citation": "Expected source, page 1"}
                ],
                "answer_sources": [{"source": "sample_2.pdf"}],
                "correct_abstention": False,
            }
        ]
    )

    assert metrics["citation_source_accuracy"] == 0.0


def test_mean_reciprocal_rank_uses_in_scope_questions_only():
    metrics = retrieval_metrics(
        [
            {
                "expected_source": "sample_1.pdf",
                "retrieved": [{"source": "sample_1.pdf"}],
                "answer_sources": [{"source": "sample_1.pdf"}],
                "correct_abstention": False,
            },
            {
                "expected_source": None,
                "retrieved": [],
                "answer_sources": [],
                "correct_abstention": True,
            },
        ]
    )

    assert metrics["mean_reciprocal_rank"] == 1.0
