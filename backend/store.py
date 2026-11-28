"""
store.py — Persist FindingSet results from persona runs into SQLite.
"""
import json
import uuid
from datetime import datetime, timezone

from db import execute, query
from agent.runner import FindingSet


def save_finding_set(fs: FindingSet) -> str:
    """Persist a FindingSet to the DB. Returns the run_id."""
    now = datetime.now(timezone.utc).isoformat()
    run_id = fs.run_id

    # Upsert into runs table
    execute(
        """
        INSERT OR REPLACE INTO runs (id, persona_id, journey_id, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (run_id, fs.persona_id, "v1_checkout", "done", now, now),
    )

    # Insert each finding
    for f in fs.findings:
        finding_id = str(uuid.uuid4())
        execute(
            """
            INSERT INTO findings
              (id, run_id, title, category, severity, severity_justification,
               priority_score, personas, journey_id, step_no, why, evidence, suggested_fix, status, reviewer_comment)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                finding_id,
                run_id,
                f.description[:200],           # title = first 200 chars of description
                f.category,
                f.severity,
                "",                            # severity_justification
                {"critical": 1.0, "major": 0.6, "minor": 0.3}.get(f.severity, 0.3),
                json.dumps([fs.persona_id]),   # personas affected
                "v1_checkout",
                1,                             # step_no (single-page run)
                f.description,
                json.dumps({"element": f.element}),
                f.suggestion,
                "pending",
                "",
            ),
        )

    return run_id


def get_all_findings() -> list[dict]:
    rows = query(
        """
        SELECT f.*, r.persona_id as persona
        FROM findings f
        JOIN runs r ON f.run_id = r.id
        ORDER BY
          CASE f.severity WHEN 'critical' THEN 0 WHEN 'major' THEN 1 ELSE 2 END,
          f.priority_score DESC
        """
    )
    return [dict(r) for r in rows]


def get_findings_by_persona(persona_id: str) -> list[dict]:
    rows = query(
        """
        SELECT f.*
        FROM findings f
        JOIN runs r ON f.run_id = r.id
        WHERE r.persona_id = ?
        ORDER BY
          CASE f.severity WHEN 'critical' THEN 0 WHEN 'major' THEN 1 ELSE 2 END
        """,
        (persona_id,),
    )
    return [dict(r) for r in rows]


def get_summary() -> dict:
    rows = query("SELECT severity, COUNT(*) as count FROM findings GROUP BY severity")
    counts = {r["severity"]: r["count"] for r in rows}
    total = sum(counts.values())
    return {
        "total": total,
        "critical": counts.get("critical", 0),
        "major": counts.get("major", 0),
        "minor": counts.get("minor", 0),
    }
