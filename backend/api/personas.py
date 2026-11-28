"""
GET  /api/personas  — list all built-in persona definitions from personas.json
"""
import json
from pathlib import Path
from fastapi import APIRouter, HTTPException

router = APIRouter(tags=["personas"])

PERSONAS_FILE = Path(__file__).parent.parent / "personas" / "personas.json"


def _load_personas() -> list[dict]:
    if not PERSONAS_FILE.exists():
        raise HTTPException(status_code=500, detail="personas.json not found")
    return json.loads(PERSONAS_FILE.read_text(encoding="utf-8"))


@router.get("/personas")
def list_personas():
    """Return all built-in persona definitions."""
    return _load_personas()


@router.get("/personas/{persona_id}")
def get_persona(persona_id: str):
    """Return a single persona by its id field."""
    personas = _load_personas()
    for p in personas:
        if p["id"] == persona_id:
            return p
    raise HTTPException(status_code=404, detail=f"Persona '{persona_id}' not found")
