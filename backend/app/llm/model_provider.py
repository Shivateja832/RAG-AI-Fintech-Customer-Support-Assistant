from __future__ import annotations

from openai import OpenAI

from backend.app.config import OPENAI_API_KEY, OPENAI_BASE_URL


def create_client() -> OpenAI | None:
    if not OPENAI_API_KEY:
        return None
    options = {"api_key": OPENAI_API_KEY, "timeout": 30.0}
    if OPENAI_BASE_URL:
        options["base_url"] = OPENAI_BASE_URL
    return OpenAI(**options)
