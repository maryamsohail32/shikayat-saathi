"""SQLite persistence for cases, drafts, traces, and escalation events."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.privacy import mask_pii

DB_PATH = Path(__file__).resolve().parent.parent / "shikayat_saathi.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    language TEXT,
    category TEXT,
    company TEXT,
    severity TEXT,
    status TEXT NOT NULL DEFAULT 'Draft ready',
    escalation_level INTEGER NOT NULL DEFAULT 1,
    authority_name TEXT,
    summary TEXT
);
CREATE TABLE IF NOT EXISTS drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL REFERENCES cases(id),
    version INTEGER NOT NULL DEFAULT 1,
    method TEXT,
    body TEXT NOT NULL,
    critic_passed INTEGER,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_traces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL REFERENCES cases(id),
    node_name TEXT NOT NULL,
    decision TEXT,
    latency_ms REAL
);
CREATE TABLE IF NOT EXISTS escalation_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id INTEGER NOT NULL REFERENCES cases(id),
    from_level INTEGER NOT NULL,
    to_level INTEGER NOT NULL,
    reason TEXT,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_cases_status ON cases(status, escalation_level);
CREATE INDEX IF NOT EXISTS idx_drafts_case ON drafts(case_id, version);
CREATE INDEX IF NOT EXISTS idx_traces_case ON agent_traces(case_id, id);
CREATE INDEX IF NOT EXISTS idx_escalations_case ON escalation_events(case_id, id);
"""


def _connect(db_path: Path | str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def save_case(state: Dict[str, Any], db_path: Path | str = DB_PATH) -> int:
    facts = state.get("facts", {})
    authority = state.get("authority") or {}
    with _connect(db_path) as conn:
        cur = conn.execute(
            "INSERT INTO cases (created_at, raw_text, language, category, company,"
            " severity, status, escalation_level, authority_name, summary)"
            " VALUES (?,?,?,?,?,?,?,?,?,?)",
            # Privacy: only PII-masked complaint text is stored. The
            # placeholder mapping is discarded, never persisted.
            (_now(), mask_pii(state.get("raw_text", "")).text,
             state.get("language"),
             state.get("category"), facts.get("company"), state.get("severity"),
             "Draft ready", int(state.get("escalation_level", 1)),
             authority.get("name"), state.get("summary_roman_urdu")))
        case_id = int(cur.lastrowid)
        if state.get("draft"):
            conn.execute(
                "INSERT INTO drafts (case_id, version, method, body, critic_passed, created_at)"
                " VALUES (?,?,?,?,?,?)",
                (case_id, 1, state.get("draft_method"), state["draft"],
                 1 if state.get("critic_passed") else 0, _now()))
        for entry in state.get("trace", []):
            conn.execute(
                "INSERT INTO agent_traces (case_id, node_name, decision, latency_ms)"
                " VALUES (?,?,?,?)",
                (case_id, entry.get("node"), entry.get("decision"),
                 entry.get("latency_ms")))
    return case_id


def list_cases(db_path: Path | str = DB_PATH) -> List[Dict[str, Any]]:
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM cases ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


def get_case(case_id: int, db_path: Path | str = DB_PATH) -> Optional[Dict[str, Any]]:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT * FROM cases WHERE id=?", (case_id,)).fetchone()
        if row is None:
            return None
        case = dict(row)
        draft = conn.execute(
            "SELECT * FROM drafts WHERE case_id=? ORDER BY version DESC LIMIT 1",
            (case_id,)).fetchone()
        case["draft"] = dict(draft) if draft else None
        case["trace"] = [dict(r) for r in conn.execute(
            "SELECT * FROM agent_traces WHERE case_id=? ORDER BY id", (case_id,))]
        case["escalations"] = [dict(r) for r in conn.execute(
            "SELECT * FROM escalation_events WHERE case_id=? ORDER BY id", (case_id,))]
    return case


def escalate_case(case_id: int, reason: str = "Company ne jawab nahi diya / masla hal nahi hua",
                  db_path: Path | str = DB_PATH) -> Optional[Dict[str, Any]]:
    with _connect(db_path) as conn:
        row = conn.execute("SELECT escalation_level FROM cases WHERE id=?",
                           (case_id,)).fetchone()
        if row is None:
            return None
        from_level = int(row["escalation_level"])
        to_level = min(from_level + 1, 3)
        conn.execute("UPDATE cases SET escalation_level=?, status=? WHERE id=?",
                     (to_level, "Escalated", case_id))
        conn.execute(
            "INSERT INTO escalation_events (case_id, from_level, to_level, reason, created_at)"
            " VALUES (?,?,?,?,?)", (case_id, from_level, to_level, reason, _now()))
    return get_case(case_id, db_path)


def update_status(case_id: int, status: str, db_path: Path | str = DB_PATH) -> None:
    with _connect(db_path) as conn:
        conn.execute("UPDATE cases SET status=? WHERE id=?", (status, case_id))
