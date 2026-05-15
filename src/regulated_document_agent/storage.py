# Code produced by Thomas Serdioukov.

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .models import WorkflowState


SCHEMA = """
CREATE TABLE IF NOT EXISTS processed_documents (
    document_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    decision TEXT NOT NULL,
    confidence REAL NOT NULL,
    extracted_fields TEXT NOT NULL,
    validation_issues TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS human_review_queue (
    review_id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    reason TEXT NOT NULL,
    reviewer TEXT,
    resolution_notes TEXT,
    reviewed_at TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    details TEXT NOT NULL,
    occurred_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS prompt_versions (
    prompt_key TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    content TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


class SQLiteWorkflowStore:
    def __init__(self, db_path: str | Path = "workflow.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(SCHEMA)
            self._ensure_review_columns(conn)
            conn.execute(
                """
                INSERT OR IGNORE INTO prompt_versions (prompt_key, version, content, status, created_at)
                VALUES (?, ?, ?, ?, datetime('now'))
                """,
                (
                    "structured_extraction",
                    "v1",
                    "Extract document_type, applicant_name, dates, amount, jurisdiction, risk_rating, and obligations.",
                    "active",
                ),
            )

    def _ensure_review_columns(self, conn: sqlite3.Connection) -> None:
        existing = {row[1] for row in conn.execute("PRAGMA table_info(human_review_queue)").fetchall()}
        for column_name, column_type in {
            "reviewer": "TEXT",
            "resolution_notes": "TEXT",
            "reviewed_at": "TEXT",
        }.items():
            if column_name not in existing:
                conn.execute(f"ALTER TABLE human_review_queue ADD COLUMN {column_name} {column_type}")

    def save_workflow(self, state: WorkflowState) -> None:
        issues = [asdict(issue) for issue in state.validation_issues]
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO processed_documents
                (document_id, filename, decision, confidence, extracted_fields, validation_issues, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    state.document_id,
                    state.document.filename,
                    state.decision.value,
                    state.confidence,
                    json.dumps(state.extracted.as_dict()),
                    json.dumps(issues),
                    state.received_at.isoformat(),
                ),
            )
            for event in state.audit_events:
                conn.execute(
                    """
                    INSERT INTO audit_log (document_id, event_type, details, occurred_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        state.document_id,
                        event["event_type"],
                        json.dumps(event["details"]),
                        event["occurred_at"],
                    ),
                )
            if state.decision.value == "needs_review":
                reason = "; ".join(issue.message for issue in state.validation_issues) or "Low model confidence."
                conn.execute(
                    """
                    INSERT INTO human_review_queue (document_id, reason, created_at)
                    VALUES (?, ?, ?)
                    """,
                    (state.document_id, reason, state.received_at.isoformat()),
                )

    def list_reviews(self, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        safe_limit = max(1, min(limit, 100))
        safe_offset = max(0, offset)
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            total = conn.execute("SELECT COUNT(*) AS count FROM human_review_queue").fetchone()["count"]
            rows = conn.execute(
                """
                SELECT review_id, document_id, status, reason, reviewer, resolution_notes, reviewed_at, created_at
                FROM human_review_queue
                ORDER BY review_id DESC
                LIMIT ?
                OFFSET ?
                """,
                (safe_limit, safe_offset),
            ).fetchall()
        return {
            "items": [dict(row) for row in rows],
            "limit": safe_limit,
            "offset": safe_offset,
            "total": total,
        }

    def update_review(self, review_id: int, status: str, reviewer: str, notes: str = "") -> dict[str, Any]:
        if status not in {"approved", "rejected"}:
            raise ValueError("Review status must be approved or rejected.")
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT review_id, document_id FROM human_review_queue WHERE review_id = ?",
                (review_id,),
            ).fetchone()
            if row is None:
                raise KeyError("Review item not found.")
            conn.execute(
                """
                UPDATE human_review_queue
                SET status = ?, reviewer = ?, resolution_notes = ?, reviewed_at = datetime('now')
                WHERE review_id = ?
                """,
                (status, reviewer, notes, review_id),
            )
            conn.execute(
                """
                INSERT INTO audit_log (document_id, event_type, details, occurred_at)
                VALUES (?, ?, ?, datetime('now'))
                """,
                (row["document_id"], "human_review_updated", json.dumps({"status": status, "reviewer": reviewer})),
            )
            updated = conn.execute(
                """
                SELECT review_id, document_id, status, reason, reviewer, resolution_notes, reviewed_at, created_at
                FROM human_review_queue
                WHERE review_id = ?
                """,
                (review_id,),
            ).fetchone()
        return dict(updated)

    def metrics(self) -> dict[str, Any]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            totals = conn.execute(
                """
                SELECT decision, COUNT(*) AS count, AVG(confidence) AS avg_confidence
                FROM processed_documents
                GROUP BY decision
                """
            ).fetchall()
            pending_reviews = conn.execute(
                "SELECT COUNT(*) AS count FROM human_review_queue WHERE status = 'pending'"
            ).fetchone()["count"]
            audit_events = conn.execute("SELECT COUNT(*) AS count FROM audit_log").fetchone()["count"]
            prompts = conn.execute(
                "SELECT prompt_key, version, status FROM prompt_versions ORDER BY prompt_key"
            ).fetchall()
        return {
            "decisions": [dict(row) for row in totals],
            "pending_reviews": pending_reviews,
            "audit_events": audit_events,
            "prompt_versions": [dict(row) for row in prompts],
        }
