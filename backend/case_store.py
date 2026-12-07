"""
backend/case_store.py
Lightweight SQLite persistence for JanSahayak AI citizen assessment cases.
Stores real assessments only — never seeds fabricated cases.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

import config

_DB_PATH = os.path.join(
    os.path.dirname(os.path.abspath(config.CHROMA_PERSIST_DIR)),
    "cases.db",
)
_LOCK = threading.Lock()


def _get_conn() -> sqlite3.Connection:
    os.makedirs(os.path.dirname(_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS cases (
            id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            title TEXT NOT NULL,
            status TEXT NOT NULL,
            description TEXT NOT NULL,
            citizen_profile TEXT,
            eligible_scheme_count INTEGER NOT NULL DEFAULT 0,
            result_json TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def create_case(
    *,
    title: str,
    status: str,
    description: str,
    citizen_profile: Optional[dict[str, Any]],
    result: dict[str, Any],
) -> dict[str, Any]:
    case_id = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc).isoformat()
    eligible_count = int(result.get("eligible_scheme_count", 0))
    with _LOCK:
        conn = _get_conn()
        try:
            conn.execute(
                """
                INSERT INTO cases (
                    id, created_at, updated_at, title, status,
                    description, citizen_profile, eligible_scheme_count, result_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    case_id,
                    now,
                    now,
                    title,
                    status,
                    description,
                    json.dumps(citizen_profile) if citizen_profile else None,
                    eligible_count,
                    json.dumps(result),
                ),
            )
            conn.commit()
        finally:
            conn.close()
    return get_case(case_id)  # type: ignore[return-value]


def list_cases() -> list[dict[str, Any]]:
    with _LOCK:
        conn = _get_conn()
        try:
            rows = conn.execute(
                """
                SELECT id, created_at, updated_at, title, status,
                       description, citizen_profile, eligible_scheme_count
                FROM cases
                ORDER BY created_at DESC
                """
            ).fetchall()
        finally:
            conn.close()
    items = []
    for row in rows:
        items.append(
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "title": row["title"],
                "status": row["status"],
                "description": row["description"],
                "citizen_profile": json.loads(row["citizen_profile"])
                if row["citizen_profile"]
                else None,
                "eligible_scheme_count": row["eligible_scheme_count"],
            }
        )
    return items


def get_case(case_id: str) -> Optional[dict[str, Any]]:
    with _LOCK:
        conn = _get_conn()
        try:
            row = conn.execute(
                "SELECT * FROM cases WHERE id = ?", (case_id,)
            ).fetchone()
        finally:
            conn.close()
    if not row:
        return None
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "title": row["title"],
        "status": row["status"],
        "description": row["description"],
        "citizen_profile": json.loads(row["citizen_profile"])
        if row["citizen_profile"]
        else None,
        "eligible_scheme_count": row["eligible_scheme_count"],
        "result": json.loads(row["result_json"]),
    }


def delete_case(case_id: str) -> bool:
    with _LOCK:
        conn = _get_conn()
        try:
            cur = conn.execute("DELETE FROM cases WHERE id = ?", (case_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()
