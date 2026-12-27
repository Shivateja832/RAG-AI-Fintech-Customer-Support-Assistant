import asyncio
from pathlib import Path

import httpx
import pytest

from app.evaluation import evaluate
from app.rag import RagEngine, load_documents

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def engine() -> RagEngine:
    return RagEngine(load_documents(ROOT / "data" / "documents"))


def test_loads_all_provided_pdfs_with_page_and_section_metadata(engine: RagEngine):
    chunks = engine.chunks

    assert {chunk.source for chunk in chunks} == {f"sample_{i}.pdf" for i in range(1, 7)}
    assert all(chunk.page >= 1 and chunk.section and chunk.text for chunk in chunks)


def test_retrieval_finds_expected_document_for_distinct_financial_topics(engine: RagEngine):
    cases = [
        ("UPI cooling period after resetting a PIN", "sample_2.pdf"),
        ("Neo credit card cashback rewards", "sample_3.pdf"),
        ("minimum balance for savings account", "sample_4.pdf"),
        ("minimum KYC validity", "sample_6.pdf"),
        ("minimum fixed deposit amount", "sample_1.pdf"),
    ]
    for question, expected_source in cases:
        assert engine.retrieve(question, limit=1)[0]["source"] == expected_source


def test_answer_cites_sources_and_cache_marks_repeat_request(engine: RagEngine):
    first = engine.answer("How long is the UPI cooling period after a PIN reset?")
    second = engine.answer("How long is the UPI cooling period after a PIN reset?")

    assert "24" in first["answer"]
    assert first["sources"][0]["source"] == "sample_2.pdf"
    assert first["sources"][0]["page"] > 0
    assert second["cached"] is True
    deposit_answer = engine.answer("What is the minimum fixed deposit amount?")
    assert "1,000" in deposit_answer["answer"]
    kyc_answer = engine.answer("What Officially Valid Documents are accepted for KYC?")
    assert "Aadhaar Card" in kyc_answer["answer"]
    assert "PAN Card" in kyc_answer["answer"]


def test_out_of_scope_question_abstains_without_sources(engine: RagEngine):
    answer = engine.answer("What is the weather forecast for Mars?")

    assert answer["answer"] == "I couldn't find this information in the provided knowledge base."
    assert answer["sources"] == []


def test_evaluation_report_has_expected_quality_metrics(engine: RagEngine):
    report = evaluate(engine)

    assert report["evaluation_count"] == 12
    assert 0 <= report["retrieval_recall_at_3"] <= 1
    assert 0 <= report["groundedness_rate"] <= 1
    assert len(report["cases"]) == report["evaluation_count"]


def test_http_chat_and_stream_return_grounded_sources(engine: RagEngine, monkeypatch: pytest.MonkeyPatch):
    from app.main import app

    monkeypatch.setattr("app.main.engine", engine)

    async def request_routes():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            home = await client.get("/")
            static = await client.get("/static/app.js")
            health = await client.get("/api/health")
            answer = await client.post(
                "/api/chat",
                json={"query": "How long is the UPI cooling period after a PIN reset?"},
            )
            stream = await client.post(
                "/api/chat/stream",
                json={"query": "How long is the UPI cooling period after a PIN reset?"},
            )
        return home, static, health, answer, stream

    home, static, health, answer, stream = asyncio.run(request_routes())

    assert home.status_code == 200
    assert "FinBase Support Assistant" in home.text
    assert static.status_code == 200
    assert health.status_code == 200
    assert health.json()["documents"] == 6
    assert answer.status_code == 200
    assert answer.json()["sources"][0]["source"] == "sample_2.pdf"
    assert stream.status_code == 200
    assert "event-stream" in stream.headers["content-type"]
    assert '"type": "metadata"' in stream.text
