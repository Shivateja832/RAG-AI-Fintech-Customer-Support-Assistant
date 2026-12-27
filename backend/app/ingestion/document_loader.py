from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

DOCUMENT_TITLES = {
    "sample_1.pdf": "FinBase Fixed Deposits & Wealth Products Master Guidelines",
    "sample_2.pdf": "FinBase Payments, UPI & Refund Settlement SOP",
    "sample_3.pdf": "FinBase Credit Cards Comprehensive Handbook & Cardholder Agreement",
    "sample_4.pdf": "FinBase Digital Savings Accounts & Banking Operations Manual",
    "sample_5.pdf": "FinBase Personal Loans Master Policy & Operational Manual",
    "sample_6.pdf": "FinBase KYC Verification, Compliance & Security Master Document",
}


@dataclass(frozen=True)
class RawPage:
    source: str
    title: str
    page: int
    text: str


def load_documents(directory: Path) -> list[RawPage]:
    paths = sorted(
        path
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in {".pdf", ".txt", ".md"}
    )
    if not paths:
        raise FileNotFoundError(f"No PDF, TXT, or Markdown documents found in {directory}")

    pages: list[RawPage] = []
    for path in paths:
        title = DOCUMENT_TITLES.get(path.name, path.stem.replace("_", " ").title())
        if path.suffix.lower() == ".pdf":
            extracted_pages = (
                (index + 1, page.extract_text() or "")
                for index, page in enumerate(PdfReader(str(path)).pages)
            )
        else:
            extracted_pages = [(1, path.read_text(encoding="utf-8"))]
        pages.extend(
            RawPage(path.name, title, page_number, text)
            for page_number, text in extracted_pages
            if text.strip()
        )
    if not pages:
        raise ValueError(f"Documents in {directory} contained no extractable text")
    return pages
