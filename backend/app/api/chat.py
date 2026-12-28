from __future__ import annotations

import json
import logging
import queue
import threading
import time
from collections.abc import Callable
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from backend.app.config import RELEVANCE_THRESHOLD
from backend.app.database.db import Database
from backend.app.schemas.chat import ChatRequest
from backend.app.services.rag_service import RAGService
from backend.app.utils.dependencies import get_database, get_rag_service

router = APIRouter(prefix="/api", tags=["chat"])
logger = logging.getLogger(__name__)


def _answer(
    service: RAGService,
    database: Database,
    request: ChatRequest,
    on_token: Callable[[str], None] | None = None,
):
    started = time.perf_counter()
    result = service.answer(
        request.query,
        [message.model_dump() for message in request.history],
        threshold=RELEVANCE_THRESHOLD,
        on_token=on_token,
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
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    def events():
        messages: queue.Queue[tuple[str, Any]] = queue.Queue()

        def run_request():
            streamed = False

            def publish_token(token: str) -> None:
                nonlocal streamed
                streamed = True
                messages.put(("token", token))

            try:
                response = _answer(service, database, request, publish_token)
                if not streamed:
                    publish_token(response["answer"])
                messages.put(("metadata", response))
            except Exception:
                logger.exception("Streaming chat request failed")
                messages.put(("error", "Answer generation failed"))
            finally:
                messages.put(("done", None))

        threading.Thread(target=run_request, daemon=True).start()
        while True:
            event_type, payload = messages.get()
            if event_type == "done":
                yield "data: [DONE]\n\n"
                break
            if event_type == "error":
                event = {"type": "error", "message": payload}
            elif event_type == "metadata":
                event = {"type": "metadata", "response": payload}
            else:
                event = {"type": "token", "text": payload}
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
