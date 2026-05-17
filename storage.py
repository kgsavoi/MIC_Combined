from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class JobStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)

    def init_db(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    original_filename TEXT NOT NULL,
                    original_path TEXT NOT NULL,
                    output_filename TEXT,
                    output_path TEXT,
                    status TEXT NOT NULL,
                    row_count INTEGER NOT NULL DEFAULT 0,
                    error_count INTEGER NOT NULL DEFAULT 0,
                    error_message TEXT,
                    created_at TEXT NOT NULL,
                    completed_at TEXT
                )
                """
            )

    def create_job(self, original_filename: str, original_path: str) -> int:
        with self._connect() as db:
            cursor = db.execute(
                """
                INSERT INTO jobs (
                    original_filename,
                    original_path,
                    status,
                    created_at
                ) VALUES (?, ?, ?, ?)
                """,
                (original_filename, original_path, "processing", _now()),
            )
            return int(cursor.lastrowid)

    def complete_job(
        self,
        job_id: int,
        *,
        output_filename: str,
        output_path: str,
        row_count: int,
        error_count: int,
    ) -> None:
        with self._connect() as db:
            db.execute(
                """
                UPDATE jobs
                SET output_filename = ?,
                    output_path = ?,
                    status = ?,
                    row_count = ?,
                    error_count = ?,
                    error_message = NULL,
                    completed_at = ?
                WHERE id = ?
                """,
                (
                    output_filename,
                    output_path,
                    "complete",
                    row_count,
                    error_count,
                    _now(),
                    job_id,
                ),
            )

    def fail_job(self, job_id: int, error_message: str) -> None:
        with self._connect() as db:
            db.execute(
                """
                UPDATE jobs
                SET status = ?,
                    error_message = ?,
                    completed_at = ?
                WHERE id = ?
                """,
                ("failed", error_message, _now(), job_id),
            )

    def get_job(self, job_id: int) -> dict[str, Any] | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
            return dict(row) if row else None

    def delete_job(self, job_id: int) -> bool:
        with self._connect() as db:
            cursor = db.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
            return cursor.rowcount > 0

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._connect() as db:
            rows = db.execute("SELECT * FROM jobs ORDER BY created_at DESC, id DESC").fetchall()
            return [dict(row) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.db_path)
        db.row_factory = sqlite3.Row
        return db


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
