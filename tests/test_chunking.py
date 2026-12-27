import pytest

from backend.app.ingestion.chunker import chunk_pages, split_text
from backend.app.ingestion.document_loader import RawPage


def test_split_text_respects_size_and_keeps_overlap_for_long_paragraphs():
    text = "alpha beta gamma. " * 220

    pieces = split_text(text, max_chars=180, overlap=30)

    assert len(pieces) > 1
    assert all(len(piece) <= 180 for piece in pieces)
    assert set(pieces[0].split()[-3:]) & set(pieces[1].split()[:5])


def test_split_text_rejects_invalid_chunk_parameters():
    with pytest.raises(ValueError):
        split_text("example", max_chars=10, overlap=10)


def test_chunks_preserve_page_section_and_faq_question_context(raw_pages, chunks):
    assert chunks
    assert all(chunk.page >= 1 and chunk.section and len(chunk.text) <= 1200 for chunk in chunks)
    faq_chunks = [chunk for chunk in chunks if "FAQ Directory" in chunk.section]
    question_chunks = [chunk for chunk in faq_chunks if "Q" in chunk.text]
    assert question_chunks
    assert all("FAQ Directory" in chunk.section for chunk in question_chunks)


def test_section_and_faq_context_continue_across_pages():
    pages = [
        RawPage(
            "loans.pdf",
            "Personal Loans",
            1,
            "Section 23: Personal Loans FAQ Directory\nQ001: First question?\n"
            "This answer contains enough text to create a useful chunk.",
        ),
        RawPage(
            "loans.pdf",
            "Personal Loans",
            2,
            "Q002: Can a personal loan be foreclosed within the first six months?\n"
            "Foreclosure is not permitted during the first six months of the loan.",
        ),
    ]

    chunks = chunk_pages(pages)

    page_two_chunks = [chunk for chunk in chunks if chunk.page == 2]
    assert page_two_chunks
    assert all("FAQ Directory" in chunk.section for chunk in page_two_chunks)
    assert all("Q002:" in chunk.text for chunk in page_two_chunks)
