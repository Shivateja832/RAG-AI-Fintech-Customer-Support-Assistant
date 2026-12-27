from __future__ import annotations

from pathlib import Path

import pytest

from backend.app.config import ROOT_DIR
from backend.app.ingestion.chunker import chunk_pages
from backend.app.ingestion.document_loader import load_documents
from backend.app.llm.answer_generator import AnswerGenerator
from backend.app.services.rag_service import RAGService


@pytest.fixture(scope="session")
def raw_pages():
    return load_documents(ROOT_DIR / "data" / "raw")


@pytest.fixture(scope="session")
def chunks(raw_pages):
    return chunk_pages(raw_pages)


@pytest.fixture(scope="session")
def rag_service(tmp_path_factory):
    return RAGService(
        ROOT_DIR / "data" / "raw",
        tmp_path_factory.mktemp("finassist-chroma"),
        AnswerGenerator(None),
    )
