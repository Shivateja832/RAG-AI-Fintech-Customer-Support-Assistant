from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from backend.app.ingestion.document_loader import RawPage
from backend.app.ingestion.preprocessor import clean_text


@dataclass(frozen=True)
class DocumentChunk:
    chunk_id: str
    source: str
    title: str
    page: int
    section: str
    text: str


def split_text(text: str, max_chars: int = 1200, overlap: int = 160) -> list[str]:
    if max_chars <= 0 or overlap < 0 or overlap >= max_chars:
        raise ValueError("Chunk size must be positive and overlap must be smaller than chunk size")
    paragraphs = [part.strip() for part in re.split(r"\n{2,}", text) if part.strip()]
    chunks: list[str] = []
    current = ""

    def split_long_paragraph(paragraph: str) -> None:
        start = 0
        while start < len(paragraph):
            end = min(start + max_chars, len(paragraph))
            if end < len(paragraph):
                boundary = max(
                    paragraph.rfind(". ", start, end),
                    paragraph.rfind("; ", start, end),
                    paragraph.rfind(" ", start, end),
                )
                if boundary > start + max_chars // 2:
                    end = boundary + 1
            piece = paragraph[start:end].strip()
            if piece:
                chunks.append(piece)
            if end >= len(paragraph):
                break
            start = max(start + 1, end - overlap)

    for paragraph in paragraphs:
        if len(paragraph) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            split_long_paragraph(paragraph)
            continue
        candidate = f"{current}\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = paragraph
    if current:
        chunks.append(current)
    return chunks


def chunk_pages(pages: list[RawPage], max_chars: int = 1200, overlap: int = 160) -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []
    current_sections: dict[str, str] = {}
    for raw_page in pages:
        text = clean_text(raw_page.text)
        headings = list(re.finditer(r"(?im)^\s*Section\s+(\d+)\s*:\s*([^\n]+)", text))
        boundaries = [match.start() for match in headings] + [len(text)]
        current_section = current_sections.get(raw_page.source, "General")
        if headings:
            blocks = []
            if headings[0].start():
                blocks.append((current_section, text[: headings[0].start()]))
            for index, heading in enumerate(headings):
                current_section = f"Section {heading.group(1)}: {heading.group(2).strip()}"
                blocks.append((current_section, text[heading.end() : boundaries[index + 1]]))
        else:
            blocks = [(current_section, text)]
        current_sections[raw_page.source] = current_section

        for section, block in blocks:
            section_blocks = (
                re.split(r"(?m)(?=^\s*Q\d{3}:)", block)
                if "FAQ Directory" in section
                else [block]
            )
            for section_block in section_blocks:
                for piece in split_text(section_block, max_chars, overlap):
                    if len(piece) < 35:
                        continue
                    chunks.append(
                        DocumentChunk(
                            chunk_id=f"{raw_page.source.removesuffix('.pdf')}-p{raw_page.page}-c{len(chunks) + 1}",
                            source=raw_page.source,
                            title=raw_page.title,
                            page=raw_page.page,
                            section=section,
                            text=piece,
                        )
                    )
    return chunks


def chunk_metadata(chunk: DocumentChunk) -> dict[str, str | int]:
    return asdict(chunk)
