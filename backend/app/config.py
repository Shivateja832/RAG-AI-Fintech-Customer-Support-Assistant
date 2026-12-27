from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
load_dotenv(ROOT_DIR / ".env")

DATA_DIR = Path(os.getenv("DATA_DIR", ROOT_DIR / "data"))
RAW_DATA_DIR = DATA_DIR / "raw"
EVALUATION_DATA_DIR = DATA_DIR / "evaluation"
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", BACKEND_DIR / "storage"))
CHROMA_DIR = Path(os.getenv("CHROMA_DIR", STORAGE_DIR / "chroma_db"))
DATABASE_PATH = Path(os.getenv("DATABASE_PATH", STORAGE_DIR / "finassist.sqlite3"))
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "").strip()
RELEVANCE_THRESHOLD = float(os.getenv("RELEVANCE_THRESHOLD", "0.06"))
