"""
Run management API.

POST /api/runs          — queue a new test run
GET  /api/runs          — list all runs
GET  /api/runs/{id}     — get a single run (clients poll this every 1–2 s)
"""
import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, HttpUrl

router = APIRouter(tags=["runs"])

# ── In-memory run store (Phase 2 wires the real runner) ──────────────────────
_runs: dict[str, dict] = {}


# ── Request / response models ─────────────────────────────────────────────────

class CreateRunRequest(BaseModel):
    url: str           # any http(s) URL or localhost URL
    persona_ids: List[str]


class RunRecord(BaseModel):
    id: str
    url: str
    persona_ids: List[str]
    status: str        # queued | running | done | error
    created_at: str    # ISO-8601
    results: List[dict]
    error: str | None = None


# ── Helpers ───────────────────────────────────────────────────────────────────

def _new_run(url: str, persona_ids: List[str]) -> dict:
    return {
        "id": str(uuid.uuid4()),
        "url": url,
        "persona_ids": persona_ids,
        "status": "queued",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "results": [],
        "error": None,
    }


# ── Routes ────────────────────────────────────────────────────────────────────

@router.post("/runs", status_code=201)
def create_run(req: CreateRunRequest, background_tasks: BackgroundTasks):
    """
    Queue a new persona test run.
    Returns the run record immediately with status='queued'.
    The agent runner will be wired here in Phase 4.
    """
    if not req.persona_ids:
        raise HTTPException(status_code=422, detail="At least one persona_id is required")

    run = _new_run(req.url, req.persona_ids)
    _runs[run["id"]] = run

    # Phase 4: background_tasks.add_task(runner.execute, run["id"])

    return run


@router.get("/runs")
def list_runs():
    """Return all run records, newest first."""
    return sorted(_runs.values(), key=lambda r: r["created_at"], reverse=True)


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    """
    Return a single run record.
    Frontend polls this endpoint every 1–2 seconds to track progress.
    """
    if run_id not in _runs:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
    return _runs[run_id]
