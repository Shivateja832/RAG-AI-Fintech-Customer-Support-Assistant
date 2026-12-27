def test_hybrid_retrieval_finds_relevant_source_and_citation(rag_service):
    results = rag_service.retrieve("UPI cooling period after resetting a PIN", limit=3)

    assert results[0]["source"] == "sample_2.pdf"
    assert results[0]["score"] > 0
    assert "page" in results[0]["citation"]


def test_retriever_returns_empty_for_blank_input(rag_service):
    assert rag_service.retrieve("   ") == []
