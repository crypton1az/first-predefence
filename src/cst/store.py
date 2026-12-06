"""Persists runs to SQLite so experiments can be compared later."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from cst.models import RunResult

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    run_id TEXT PRIMARY KEY,
    target TEXT,
    transport TEXT,
    started_at TEXT,
    payload TEXT
)
"""


def save_run(run: RunResult, db_path: str | Path = "runs/cst.db") -> None:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(SCHEMA)
        conn.execute(
            "INSERT OR REPLACE INTO runs VALUES (?, ?, ?, ?, ?)",
            (run.run_id, run.target, run.transport, run.started_at.isoformat(), run.model_dump_json()),
        )


def load_run(run_id: str, db_path: str | Path = "runs/cst.db") -> RunResult:
    with sqlite3.connect(db_path) as conn:
        row = conn.execute("SELECT payload FROM runs WHERE run_id = ?", (run_id,)).fetchone()
    if row is None:
        raise KeyError(run_id)
    return RunResult.model_validate_json(row[0])
