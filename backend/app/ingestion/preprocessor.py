from __future__ import annotations

import re


def clean_text(text: str) -> str:
    text = text.replace("\x00", " ").replace("\ufeff", " ")
    text = re.sub(r"[\t\f\v ]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(
        r"(?m)^\s*[\u007f•▪-]?\s*\[Section\s+\d+:.*?\]\(#section-\d+\)\s*$",
        "",
        text,
    )
    text = re.sub(r"(?m)^\s*Table of Contents\s*$", "", text)
    return text.strip()
