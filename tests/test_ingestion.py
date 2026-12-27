from backend.app.ingestion.document_loader import RawPage
from backend.app.ingestion.preprocessor import clean_text


def test_loader_extracts_all_six_pdf_sources_and_page_numbers(raw_pages):
    sources = {page.source for page in raw_pages}

    assert sources == {f"sample_{index}.pdf" for index in range(1, 7)}
    assert all(isinstance(page, RawPage) and page.page >= 1 and page.text for page in raw_pages)


def test_preprocessor_removes_toc_noise_without_losing_policy_text():
    cleaned = clean_text(
        "Table of Contents\n[Section 1: Heading](#section-1)\n"
        "Section 1: Real Terms\n\tMinimum deposit: 1,000\n\n\nAdditional clause."
    )

    assert "Table of Contents" not in cleaned
    assert "[Section 1: Heading]" not in cleaned
    assert "Minimum deposit: 1,000" in cleaned
    assert "Additional clause." in cleaned
