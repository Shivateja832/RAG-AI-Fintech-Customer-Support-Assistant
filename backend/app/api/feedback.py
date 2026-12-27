from fastapi import APIRouter, Depends

from backend.app.database.db import Database
from backend.app.schemas.chat import FeedbackRequest
from backend.app.utils.dependencies import get_database

router = APIRouter(prefix="/api/feedback", tags=["feedback"])


@router.post("", status_code=201)
def submit_feedback(
    request: FeedbackRequest,
    database: Database = Depends(get_database),
):
    feedback_id = database.record_feedback(request.rating, request.comment)
    return {"id": feedback_id, "status": "recorded"}
