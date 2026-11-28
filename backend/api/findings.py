"""
api/findings.py — REST endpoints for persona findings.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from db import init_db
from store import get_all_findings, get_findings_by_persona, get_summary

router = APIRouter(prefix="/findings", tags=["findings"])


@router.get("/")
def list_findings():
    """Return all findings sorted by severity."""
    init_db()
    return get_all_findings()


@router.get("/summary")
def findings_summary():
    """Return count breakdown by severity."""
    init_db()
    return get_summary()


@router.get("/persona/{persona_id}")
def findings_by_persona(persona_id: str):
    """Return findings for a specific persona."""
    init_db()
    findings = get_findings_by_persona(persona_id)
    if not findings:
        raise HTTPException(status_code=404, detail=f"No findings for persona '{persona_id}'")
    return findings


class FindingStatusUpdate(BaseModel):
    status: str   # "accepted" | "rejected"
    reviewer_comment: str = ""


@router.patch("/{finding_id}")
def update_finding_status(finding_id: str, body: FindingStatusUpdate):
    """Accept or reject a finding."""
    from db import execute
    execute(
        "UPDATE findings SET status=?, reviewer_comment=? WHERE id=?",
        (body.status, body.reviewer_comment, finding_id),
    )
    return {"ok": True, "id": finding_id, "status": body.status}
