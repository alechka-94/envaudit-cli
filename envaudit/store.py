"""SQLite persistence for audit runs."""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    env_path TEXT NOT NULL,
    schema_path TEXT NOT NULL,
    ok INTEGER NOT NULL,
    missing_count INTEGER NOT NULL,
    empty_count INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS findings (
    run_id INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    key TEXT NOT NULL,
    status TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT ''
);
"""


class AuditStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.connection = sqlite3.connect(self.path)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(SCHEMA)

    def close(self) -> None:
        self.connection.close()

    def __enter__(self) -> "AuditStore":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def record(self, report) -> int:
        cursor = self.connection.execute(
            "INSERT INTO runs (env_path, schema_path, ok, missing_count, empty_count) VALUES (?, ?, ?, ?, ?)",
            (report.env_path, report.schema_path, int(report.ok), len(report.missing), len(report.empty)),
        )
        run_id = int(cursor.lastrowid)
        self.connection.executemany(
            "INSERT INTO findings (run_id, key, status, detail) VALUES (?, ?, ?, ?)",
            [(run_id, f.key, f.status, f.detail) for f in report.findings],
        )
        self.connection.commit()
        return run_id

    def latest(self) -> dict | None:
        row = self.connection.execute(
            "SELECT * FROM runs ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None

    def history(self, limit: int = 10) -> list[dict]:
        rows = self.connection.execute(
            "SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(row) for row in rows]
