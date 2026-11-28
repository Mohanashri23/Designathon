"""
PersonaX FastAPI backend — main entry point.
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.runs import router as runs_router
from api.personas import router as personas_router
from api.findings import router as findings_router
from db import init_db

# Initialise DB tables on startup
init_db()

# Load .env from this directory
load_dotenv(Path(__file__).parent / ".env")

app = FastAPI(
    title="PersonaX API",
    version="0.1.0",
    description="AI Persona-Based UX Testing Agent",
)

# Allow Vite dev server and production build origins
ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",  # vite preview
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(runs_router, prefix="/api")
app.include_router(personas_router, prefix="/api")
app.include_router(findings_router, prefix="/api")

# Serve generated report files
reports_dir = Path(__file__).parent / "reports"
reports_dir.mkdir(exist_ok=True)
app.mount("/reports", StaticFiles(directory=str(reports_dir)), name="reports")


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok", "service": "PersonaX API", "version": "0.1.0"}
