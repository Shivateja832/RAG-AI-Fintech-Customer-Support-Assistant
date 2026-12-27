from fastapi import Request

from backend.app.database.db import Database
from backend.app.services.rag_service import RAGService


def get_rag_service(request: Request) -> RAGService:
    return request.app.state.rag_service


def get_database(request: Request) -> Database:
    return request.app.state.database
