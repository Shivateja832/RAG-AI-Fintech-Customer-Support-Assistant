from fastapi import APIRouter, Depends

from backend.app.services.rag_service import RAGService
from backend.app.utils.dependencies import get_rag_service

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.get("")
def list_documents(service: RAGService = Depends(get_rag_service)):
    return {"documents": service.documents()}
