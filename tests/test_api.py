import asyncio
import json

import httpx

from backend.app.config import FRONTEND_DIST, ROOT_DIR
from backend.app.database.db import Database
from backend.app.main import app


def test_api_endpoints_chat_documents_evaluation_analytics_feedback(rag_service, tmp_path):
    app.state.rag_service = rag_service
    database = Database(tmp_path / "api.sqlite3")
    database.initialize()
    app.state.database = database

    async def call_api():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            home = await client.get("/")
            chat = await client.post(
                "/api/chat",
                json={"query": "How long is the UPI cooling period after resetting a PIN?"},
            )
            stream = await client.post(
                "/api/chat/stream",
                json={"query": "How long is the UPI cooling period after resetting a PIN?"},
            )
            documents = await client.get("/api/documents")
            evaluation = await client.get("/api/evaluation")
            feedback = await client.post(
                "/api/feedback",
                json={"rating": 5, "comment": "Helpful and cited."},
            )
            analytics = await client.get("/api/analytics")
            health = await client.get("/api/health")
        return home, chat, stream, documents, evaluation, feedback, analytics, health

    home, chat, stream, documents, evaluation, feedback, analytics, health = asyncio.run(call_api())

    if (FRONTEND_DIST / "index.html").is_file():
        assert home.status_code == 200
        assert "FinAssist AI" in home.text
    else:
        assert home.status_code == 503
        assert home.json()["detail"] == "Frontend is not built. Run npm run build in frontend/."
    assert chat.status_code == 200
    assert chat.json()["sources"][0]["source"] == "sample_2.pdf"
    assert stream.status_code == 200
    assert "event-stream" in stream.headers["content-type"]
    assert '"type": "metadata"' in stream.text
    assert documents.status_code == 200 and len(documents.json()["documents"]) == 6
    expected_evaluation_count = len(
        json.loads((ROOT_DIR / "evaluation" / "test_questions.json").read_text(encoding="utf-8"))
    )
    assert evaluation.status_code == 200
    assert evaluation.json()["evaluation_count"] == expected_evaluation_count
    assert feedback.status_code == 201
    assert analytics.json()["total_requests"] == 2
    assert analytics.json()["feedback_count"] == 1
    assert health.status_code == 200 and health.json()["documents"] == 6
