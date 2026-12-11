-- Shikayat Saathi: actual implemented SQLite schema (v4).
-- Source of truth is core/db.py SCHEMA; tests/test_db.py checks this file
-- creates the same tables. LangGraph MemorySaver checkpointer state is
-- in-memory only and is NOT part of this schema.
-- Planned tables from the draft pack (case_facts, clarifications,
-- authorities, eval_runs, eval_case_results) are intentionally absent:
-- facts/clarifications live in graph/session state, authorities live in
-- data/authorities.json, and evaluation results live in eval/results/.
PRAGMA foreign_keys = ON;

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
