# backend/db.py
"""SQLite helper for PersonaX backend.
Provides functions to initialise the database, obtain a connection, and simple
CRUD helpers used by the Flask routes.
"""

import os
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Tuple

DB_PATH = Path(__file__).parent / "db.sqlite"


def get_connection() -> sqlite3.Connection:
    """Return a SQLite connection with ``row_factory`` set to ``sqlite3.Row``.
    Caller is responsible for closing the connection.
    """
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they do not exist.
    This function is idempotent – it can be called on every start‑up.
    """
    conn = get_connection()
    cur = conn.cursor()
    # Runs table
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS runs (
            id TEXT PRIMARY KEY,
            persona_id TEXT NOT NULL,
            journey_id TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    # Journey runs (aggregated outcome)
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS journey_runs (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            persona_id TEXT NOT NULL,
            journey_id TEXT NOT NULL,
            outcome TEXT NOT NULL,
            abandon_step INTEGER,
            total_steps INTEGER,
            FOREIGN KEY(run_id) REFERENCES runs(id)
        )
        """
    )
    # Steps table – stores per‑step data and friction metadata as JSON strings
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS steps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT NOT NULL,
            step_no INTEGER NOT NULL,
            url TEXT NOT NULL,
            screenshot_path TEXT,
            thought TEXT,
            action TEXT,
            target_selector TEXT,
            bbox TEXT,
            confusion REAL,
            dead_end INTEGER,
            repeated_action INTEGER,
            FOREIGN KEY(run_id) REFERENCES runs(id)
        )
        """
    )
    # Findings table – enriched by Gemini later
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS findings (
            id TEXT PRIMARY KEY,
            run_id TEXT NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            severity TEXT NOT NULL,
            severity_justification TEXT,
            priority_score REAL,
            personas TEXT,  -- JSON array of persona ids affected
            journey_id TEXT,
            step_no INTEGER,
            why TEXT,
            evidence TEXT,  -- JSON string of raw issue data
            suggested_fix TEXT,
            status TEXT,    -- pending|accepted|rejected
            reviewer_comment TEXT,
            FOREIGN KEY(run_id) REFERENCES runs(id)
        )
        """
    )
    conn.commit()
    conn.close()


def query(sql: str, params: Tuple[Any, ...] = ()) -> List[sqlite3.Row]:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def execute(sql: str, params: Tuple[Any, ...] = ()) -> None:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(sql, params)
    conn.commit()
    conn.close()
