from __future__ import annotations

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from backend.app.api import analytics, chat, documents, evaluation, feedback
from backend.app.config import CHROMA_DIR, DATABASE_PATH, FRONTEND_DIST, LOG_LEVEL, RAW_DATA_DIR
from backend.app.database.db import Database
from backend.app.llm.answer_generator import AnswerGenerator
from backend.app.llm.model_provider import create_client
from backend.app.services.rag_service import RAGService

logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    database = Database(DATABASE_PATH)
    database.initialize()
    application.state.database = database
    application.state.rag_service = RAGService(
        RAW_DATA_DIR,
        CHROMA_DIR,
        AnswerGenerator(create_client()),
    )
    yield


app = FastAPI(
    title="FinAssist AI Customer Support",
    description="Financial customer support grounded in the supplied knowledge base.",
    version="1.0.0",
    lifespan=lifespan,
)

for route in (chat.router, documents.router, evaluation.router, analytics.router, feedback.router):
    app.include_router(route)


@app.get("/api/health", tags=["health"])
def health():
    service = getattr(app.state, "rag_service", None)
    return {
        "status": "ok" if service else "starting",
        "documents": len(service.documents()) if service else 0,
        "chunks": len(service.chunks) if service else 0,
    }


@app.get("/", include_in_schema=False)
def home():
    index = FRONTEND_DIST / "index.html"
    if not index.is_file():
        raise HTTPException(status_code=503, detail="Frontend is not built. Run npm run build in frontend/.")
    return FileResponse(index)


@app.get("/{asset_path:path}", include_in_schema=False)
def frontend_asset(asset_path: str):
    candidate = (FRONTEND_DIST / asset_path).resolve()
    if FRONTEND_DIST.resolve() not in candidate.parents or not candidate.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(candidate)
