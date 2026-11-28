# PersonaX — AI Persona-Based UX Testing Agent

> **Hackathon project** · 12 hrs · Team of 3

## What it does
PersonaX simulates 5 AI personas (first-time user, elderly user, low-vision user,
non-native English speaker, impatient power user) navigating a real browser. It records
where each persona struggles, checks accessibility, and produces a prioritised UX report
with suggested fixes. A UX/QA lead reviews and accepts findings.

---

## Stack
| Layer | Tech |
|-------|------|
| Demo target app | Flask 3, port **5001** |
| AI + API backend | FastAPI, Uvicorn, xAI Grok via OpenAI SDK, Playwright, port **8000** |
| Frontend dashboard | React 19 + TypeScript + Vite + Tailwind CSS v4, port **5173** |



---

## Quick Start

### 1. Demo app (test target)
```powershell
cd demo_app
.venv\Scripts\activate        # or: python -m venv .venv && .venv\Scripts\pip install -r requirements.txt
python app.py
# → http://localhost:5001/v1  (bad UX)
# → http://localhost:5001/v2  (good UX)
```

### 2. Backend API
```powershell
cd backend
# Copy and fill in your Gemini key:
Copy-Item .env.example .env   # then edit GEMINI_API_KEY
.venv\Scripts\activate
uvicorn main:app --reload --port 8000
# → http://localhost:8000/health
# → http://localhost:8000/docs  (Swagger UI)
```

### 3. Frontend dashboard
```powershell
cd frontend
npm run dev
# → http://localhost:5173
```

---

## Personas (`backend/personas/personas.json`)
Adding a new persona = one JSON object in that file. No code changes needed.

| ID | Name |
|----|------|
| `first_time_user` | 🧑 First-Time User |
| `elderly_user` | 👴 Elderly User |
| `low_vision_user` | 👁️ Low-Vision User |
| `non_native_speaker` | 🌍 Non-Native English Speaker |
| `impatient_power_user` | ⚡ Impatient Power User |

---

## Environment variables (`backend/.env`)
```
GEMINI_API_KEY=your-key-here
GEMINI_MODEL=gemini-1.5-flash
CACHE_ONLY=0          # set 1 to run from disk cache without a live key
CACHE_DIR=./cache
BROWSER_HEADLESS=true
BROWSER_TIMEOUT_MS=30000
```

---

## Phase roadmap
| Phase | Status | Description |
|-------|--------|-------------|
| 1 | ✅ | Scaffold, demo app, backend skeleton, frontend shell |
| 2 | ⏳ | Gemini LLM client + persona reasoning |
| 3 | ⏳ | Playwright browser automation |
| 4 | ⏳ | Test orchestrator |
| 5 | ⏳ | Report generator (HTML + JSON) |
| 6 | ⏳ | Live dashboard with QA review |
| 7 | ⏳ | Polish + Jira CSV bonus |
