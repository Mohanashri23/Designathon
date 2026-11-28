"""
runner.py — Persona agent loop (Phase 3).

For each (persona, url) pair:
  1. Opens the page in Playwright
  2. Captures a screenshot + visible elements
  3. Sends a structured prompt to the LLM as the persona
  4. Parses the JSON findings
  5. Returns a FindingSet for the reporter
"""
import asyncio
import json
import os
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agent.browser import BrowserController
from agent.llm import LLMClient, _hash_prompt, _hash_bytes, _cache, LLM_MODEL, LLM_PROVIDER

SCREENSHOT_DIR = Path(__file__).parent.parent / "tmp_screenshots"


@dataclass
class Finding:
    severity: str          # "critical" | "major" | "minor"
    category: str          # e.g. "accessibility", "copy", "layout", "flow"
    description: str
    element: str = ""      # element or area affected
    suggestion: str = ""   # recommended fix


@dataclass
class FindingSet:
    run_id: str
    persona_id: str
    persona_name: str
    url: str
    screenshot_path: str
    findings: list[Finding] = field(default_factory=list)
    raw_llm_response: str = ""
    latency_s: float = 0.0
    from_cache: bool = False
    error: str = ""


SYSTEM_PROMPT_TEMPLATE = """You are simulating a real user testing a web page.

PERSONA:
  Name: {name}
  Tech literacy: {tech_literacy}
  Goals: {goals}
  Frustrations: {frustrations}
  {accessibility}

{persona_hint}

TASK:
Examine the page described below (visible elements + text) and identify UX problems
from the perspective of this specific persona.

OUTPUT FORMAT — return ONLY a valid JSON object, no prose:
{{
  "summary": "One-sentence overall impression",
  "findings": [
    {{
      "severity": "critical|major|minor",
      "category": "accessibility|copy|layout|flow|performance|trust",
      "description": "Specific problem observed",
      "element": "Which element or area",
      "suggestion": "How to fix it"
    }}
  ]
}}

Aim for 3–6 findings. Focus on problems this persona would actually encounter, not generic UX advice.
"""


def _build_system_prompt(persona: dict) -> str:
    access = persona.get("accessibility_needs", [])
    access_str = f"Accessibility needs: {', '.join(access)}" if access else ""
    return SYSTEM_PROMPT_TEMPLATE.format(
        name=persona["name"],
        tech_literacy=persona.get("tech_literacy", "medium"),
        goals="; ".join(persona.get("goals", [])),
        frustrations="; ".join(persona.get("frustrations", [])),
        accessibility=access_str,
        persona_hint=persona.get("system_prompt_hint", ""),
    )


def _build_user_prompt(url: str, elements: list[dict], page_text: str) -> str:
    el_lines = []
    for el in elements[:20]:
        parts = [el["tag"]]
        if el.get("type"):
            parts.append(f'type="{el["type"]}"')
        if el.get("text"):
            parts.append(f'"{el["text"]}"')
        el_lines.append("  - " + " ".join(parts))

    return f"""URL: {url}

VISIBLE INTERACTIVE ELEMENTS:
{chr(10).join(el_lines) if el_lines else "  (none detected)"}

PAGE TEXT (first 1500 chars):
{page_text[:1500]}

Analyse the above and return your JSON findings now.
"""


class PersonaRunner:
    """
    Orchestrates a full test run for one (persona, url) pair.
    Call `await runner.execute()` to run.
    """

    def __init__(self, persona: dict, url: str, run_id: str = None):
        self.persona = persona
        self.url = url
        self.run_id = run_id or str(uuid.uuid4())[:8]
        self._llm = LLMClient()
        self._browser = BrowserController(
            headless=os.getenv("BROWSER_HEADLESS", "true").lower() in ("1", "true", "yes"),
            timeout_ms=int(os.getenv("BROWSER_TIMEOUT_MS", "30000")),
        )

    async def execute(self) -> FindingSet:
        result = FindingSet(
            run_id=self.run_id,
            persona_id=self.persona["id"],
            persona_name=self.persona["name"],
            url=self.url,
            screenshot_path="",
        )

        try:
            # 1. Open browser
            await self._browser.start()
            await self._browser.goto(self.url)

            # 2. Capture screenshot
            shot_path = SCREENSHOT_DIR / f"{self.run_id}_{self.persona['id']}.png"
            await self._browser.screenshot(str(shot_path))
            result.screenshot_path = str(shot_path)

            # 3. Extract page context
            elements = await self._browser.get_clickable_elements()
            page_text = await self._browser.get_page_text()

        finally:
            await self._browser.close()

        # 4. Build prompts
        system_prompt = _build_system_prompt(self.persona)
        user_prompt = _build_user_prompt(self.url, elements, page_text)

        # 5. Check cache (include screenshot hash for vision)
        shot_bytes = Path(result.screenshot_path).read_bytes() if result.screenshot_path else b""
        image_hash = _hash_bytes(shot_bytes) if shot_bytes else ""
        combined = f"System: {system_prompt}\nUser: {user_prompt}"
        cache_key = self._llm._make_cache_key("complete", LLM_PROVIDER, LLM_MODEL, _hash_prompt(combined), image_hash)
        cached = self._llm._get_cached(cache_key)

        if cached is not None:
            result.raw_llm_response = cached
            result.from_cache = True
        else:
            # 6. Call LLM (text-only; vision added when provider supports it)
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ]
            start = time.perf_counter()
            raw = self._llm._call_api(messages)
            result.latency_s = time.perf_counter() - start
            result.raw_llm_response = raw
            self._llm._set_cached(cache_key, raw)

        # 7. Parse findings
        try:
            parsed = json.loads(result.raw_llm_response)
            result.findings = [
                Finding(
                    severity=f.get("severity", "minor"),
                    category=f.get("category", "general"),
                    description=f.get("description", ""),
                    element=f.get("element", ""),
                    suggestion=f.get("suggestion", ""),
                )
                for f in parsed.get("findings", [])
            ]
        except (json.JSONDecodeError, KeyError) as exc:
            result.error = f"JSON parse failed: {exc}"

        return result
