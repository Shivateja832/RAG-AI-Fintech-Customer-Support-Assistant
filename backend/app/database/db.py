from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


class Database:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize(self) -> None:
        with closing(self.connect()) as connection:
            with connection:
                connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS request_logs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        retrieval_ms REAL NOT NULL,
                        generation_ms REAL NOT NULL,
                        confidence REAL NOT NULL,
                        cited_sources INTEGER NOT NULL,
                        abstained INTEGER NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS feedback (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                        comment TEXT
                    );
                    """
                )

    def record_request(self, result: dict[str, Any]) -> None:
        with closing(self.connect()) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO request_logs
                        (retrieval_ms, generation_ms, confidence, cited_sources, abstained)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        result["retrieval_ms"],
                        result["generation_ms"],
                        result["confidence"],
                        len(result["sources"]),
                        int(not result["sources"]),
                    ),
                )

    def record_feedback(self, rating: int, comment: str | None) -> int:
        with closing(self.connect()) as connection:
            with connection:
                cursor = connection.execute(
                    "INSERT INTO feedback (rating, comment) VALUES (?, ?)",
                    (rating, comment),
                )
                return int(cursor.lastrowid)

    def analytics(self) -> dict[str, Any]:
        with closing(self.connect()) as connection:
            requests = connection.execute(
                """
                SELECT COUNT(*) AS total_requests,
                       COALESCE(AVG(retrieval_ms), 0) AS average_retrieval_ms,
                       COALESCE(AVG(generation_ms), 0) AS average_generation_ms,
                       COALESCE(AVG(confidence), 0) AS average_confidence,
                       COALESCE(SUM(abstained), 0) AS abstentions
                FROM request_logs
                """
            ).fetchone()
            feedback = connection.execute(
                "SELECT COUNT(*) AS feedback_count, COALESCE(AVG(rating), 0) AS average_rating FROM feedback"
            ).fetchone()
        return {
            **dict(requests),
            **dict(feedback),
        }
