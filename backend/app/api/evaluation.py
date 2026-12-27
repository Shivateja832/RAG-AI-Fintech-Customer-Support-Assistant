from fastapi import APIRouter, Depends

from evaluation.run_evaluation import evaluate_service
from backend.app.services.rag_service import RAGService
from backend.app.utils.dependencies import get_rag_service

router = APIRouter(prefix="/api/evaluation", tags=["evaluation"])


@router.get("")
def evaluation(service: RAGService = Depends(get_rag_service)):
    return evaluate_service(service)
