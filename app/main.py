from __future__ import annotations

import json
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.evaluation import evaluate
from app.rag import RagEngine, load_documents

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
DOCUMENTS_DIR = Path(os.getenv("DOCUMENTS_DIR", BASE_DIR / "data" / "documents"))
STATIC_DIR = BASE_DIR / "static"

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)
engine: RagEngine | None = None


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    get_engine()
    yield


app = FastAPI(
    title="FinBase Customer Support RAG",
    description="Grounded financial customer support with citations from the supplied knowledge base.",
    version="1.0.0",
    lifespan=lifespan,
)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    history: list[Message] = Field(default_factory=list, max_length=12)


def get_engine() -> RagEngine:
    global engine
    if engine is None:
        engine = RagEngine(load_documents(DOCUMENTS_DIR))
    return engine


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/static/{filename}", include_in_schema=False)
def static_file(filename: str) -> FileResponse:
    if filename not in {"app.js", "styles.css"}:
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(STATIC_DIR / filename)


@app.get("/api/health")
def health() -> dict[str, object]:
    index = get_engine()
    return {
        "status": "ok",
        "documents": len({chunk.source for chunk in index.chunks}),
        "chunks": len(index.chunks),
        "llm_configured": bool(os.getenv("OPENAI_API_KEY", "").strip()),
    }


@app.post("/api/chat")
def chat(request: ChatRequest) -> dict[str, object]:
    try:
        return get_engine().answer(
            request.query,
            [message.model_dump() for message in request.history],
        )
    except (ValueError, FileNotFoundError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=502, detail="Answer generation failed") from error


@app.post("/api/chat/stream")
def chat_stream(request: ChatRequest) -> StreamingResponse:
    try:
        response = get_engine().answer(
            request.query,
            [message.model_dump() for message in request.history],
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.exception("Streaming chat request failed")
        raise HTTPException(status_code=502, detail="Answer generation failed") from error

    def events():
        answer = response["answer"]
        for start in range(0, len(answer), 28):
            event = {"type": "token", "text": answer[start : start + 28]}
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
        yield f"data: {json.dumps({'type': 'metadata', 'response': response}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/evaluation")
def evaluation() -> dict[str, object]:
    started = time.perf_counter()
    report = evaluate(get_engine())
    report["evaluation_latency_ms"] = round((time.perf_counter() - started) * 1000, 2)
    return report
