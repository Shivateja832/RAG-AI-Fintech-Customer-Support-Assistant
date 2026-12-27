from __future__ import annotations

import json
import logging
import time

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from backend.app.config import RELEVANCE_THRESHOLD
from backend.app.database.db import Database
from backend.app.schemas.chat import ChatRequest
from backend.app.services.rag_service import RAGService
from backend.app.utils.dependencies import get_database, get_rag_service

router = APIRouter(prefix="/api", tags=["chat"])
logger = logging.getLogger(__name__)


def _answer(service: RAGService, database: Database, request: ChatRequest):
    started = time.perf_counter()
    result = service.answer(
        request.query,
        [message.model_dump() for message in request.history],
        threshold=RELEVANCE_THRESHOLD,
    )
    database.record_request(result)
    logger.info("Chat request completed in %.2f ms", (time.perf_counter() - started) * 1000)
    return result


@router.post("/chat")
def chat(
    request: ChatRequest,
    service: RAGService = Depends(get_rag_service),
    database: Database = Depends(get_database),
):
    try:
        return _answer(service, database, request)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=502, detail="Answer generation failed") from error


@router.post("/chat/stream")
def chat_stream(
    request: ChatRequest,
    service: RAGService = Depends(get_rag_service),
    database: Database = Depends(get_database),
):
    try:
        response = _answer(service, database, request)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        logger.exception("Streaming chat request failed")
        raise HTTPException(status_code=502, detail="Answer generation failed") from error

    def events():
        for start in range(0, len(response["answer"]), 28):
            yield f"data: {json.dumps({'type': 'token', 'text': response['answer'][start:start + 28]}, ensure_ascii=False)}\n\n"
        yield f"data: {json.dumps({'type': 'metadata', 'response': response}, ensure_ascii=False)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
