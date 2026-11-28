"""
elderly_j2_run.py — Run the Elderly User persona on the checkout journey (J2) using text‑only LLM.

The script:
  1. Starts Playwright, opens the checkout page.
  2. Extracts a *compact* element list (id, tag, visible text, aria‑label, placeholder, input type, font‑size, colour, background, size, visibility, viewport, order).
  3. Sends a system prompt describing the persona and a user prompt containing URL, page title, headings, error text, and the element list.
  4. Calls LLMClient.step() → receives JSON with fields:
        persona_thought, action, target_id, text, confusion, friction_note
  5. Executes the action (click/type/press/scroll/wait).
  6. Saves a screenshot for the step, logs the step details.
  7. Stops on success (no further actionable elements), give_up, max steps (10), repeated identical actions, or confusion >=8 for 2 consecutive steps.

All screenshots are saved under ``backend/tmp_screenshots`` for replay.
"""
import asyncio
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from agent.browser import BrowserController
from agent.llm import LLMClient, StepResponse

# -----------------------------------------------------------------------------
# Configuration
# -----------------------------------------------------------------------------
URL = "http://127.0.0.1:5001/v1"  # J2 checkout page (v1 template)
MAX_STEPS = 10
MAX_REPEATS = 3
CONFUSION_THRESHOLD = 8

# -----------------------------------------------------------------------------
# Helper: build compact element list via Playwright evaluate
# -----------------------------------------------------------------------------
async def _extract_elements(page) -> List[Dict[str, Any]]:
    """Return a list of element metadata dictionaries.

    The JavaScript runs in the page context and extracts the fields required by the
    spec. ``order`` is the DOM order (index). ``in_viewport`` is true if the element
    is within the current viewport.
    """
    script = """() => {
        const els = Array.from(document.querySelectorAll('input, button, select, textarea, a, [role="button"], [role="link"]'));
        const viewportWidth = window.innerWidth;
        const viewportHeight = window.innerHeight;
        return els.map((el, idx) => {
            const style = window.getComputedStyle(el);
            const rect = el.getBoundingClientRect();
            const isVisible = rect.width > 0 && rect.height > 0 && style.visibility !== 'hidden' && style.display !== 'none';
            const inViewport = rect.top < viewportHeight && rect.bottom > 0 && rect.left < viewportWidth && rect.right > 0;
            return {
                id: el.id || `elem_${idx}`,
                tag: el.tagName.toLowerCase(),
                role: el.getAttribute('role') || null,
                visible_text: (el.innerText || '').trim().slice(0, 80),
                aria_label: el.getAttribute('aria-label') || null,
                placeholder: el.getAttribute('placeholder') || null,
                input_type: el.type || null,
                font_size: parseFloat(style.fontSize) || null,
                text_color: style.color || null,
                background_color: style.backgroundColor || null,
                width: Math.round(rect.width),
                height: Math.round(rect.height),
                visibility: isVisible,
                in_viewport: inViewport,
                order: idx,
            };
        }).filter(e => e.visibility);
    }"""
    return await page.evaluate(script)

# -----------------------------------------------------------------------------
# Prompt builders
# -----------------------------------------------------------------------------
def _system_prompt() -> str:
    return """You are simulating an elderly user (age 72) testing a checkout page.
    The user has reduced visual acuity and prefers large, high‑contrast UI.
    Provide concise, first‑person thoughts and a single next action.
    Return ONLY valid JSON matching the schema:
    {"persona_thought": str, "action": "click"|"type"|"press"|"scroll"|"wait"|"give_up"|"done", "target_id": str|null, "text": str|null, "confusion": int, "friction_note": str|null}
    """

def _user_prompt(url: str, title: str, headings: List[str], element_list: List[Dict[str, Any]]) -> str:
    el_lines = []
    for el in element_list:
        parts = [f"id={el['id']}", f"tag={el['tag']}"]
        if el['placeholder']:
            parts.append(f"placeholder={el['placeholder']}")
        if el['visible_text']:
            parts.append(f"text={el['visible_text']}")
        el_lines.append("  - " + ", ".join(parts))
    return f"""URL: {url}\nTitle: {title}\nHeadings: {', '.join(headings)}\n\nELEMENTS (compact):\n{chr(10).join(el_lines)}\n\nPick the next action for the elderly user."""

# -----------------------------------------------------------------------------
# Action executor
# -----------------------------------------------------------------------------
async def _perform_action(browser: BrowserController, resp: StepResponse) -> None:
    if resp.action == "click" and resp.target_id:
        try:
            await browser._page.click(f"#{resp.target_id}")
        except Exception:
            # fallback: try selector by placeholder (extract from element list)
            placeholder = None
            # Retrieve the element list again (fast) to map id->placeholder
            elements = await _extract_elements(browser._page)
            for el in elements:
                if el["id"] == resp.target_id and el.get("placeholder"):
                    placeholder = el["placeholder"]
                    break
            if placeholder:
                await browser._page.click(f"[placeholder='{placeholder}']")
            else:
                raise

    elif resp.action == "type" and resp.target_id and resp.text is not None:
        try:
            await browser._page.fill(f"#{resp.target_id}", resp.text)
        except Exception:
            placeholder = None
            elements = await _extract_elements(browser._page)
            for el in elements:
                if el["id"] == resp.target_id and el.get("placeholder"):
                    placeholder = el["placeholder"]
                    break
            if placeholder:
                await browser._page.fill(f"[placeholder='{placeholder}']", resp.text)
            else:
                raise

    elif resp.action == "press":
        await browser._page.keyboard.press(resp.text or "Enter")
    elif resp.action == "scroll":
        await browser._page.evaluate("window.scrollBy(0, 200)")
    elif resp.action == "wait":
        await asyncio.sleep(1)
    # give_up and done are no‑ops here

# -----------------------------------------------------------------------------
# Main runner
# -----------------------------------------------------------------------------
async def run_elderly():
    client = LLMClient()
    browser = BrowserController(headless=os.getenv("BROWSER_HEADLESS", "true").lower() in ("1", "true", "yes"))
    await browser.start()
    await browser.goto(URL)
    steps_log: List[Dict[str, Any]] = []
    last_action: Optional[str] = None
    repeat_count = 0
    high_confusion_streak = 0

    for step_no in range(1, MAX_STEPS + 1):
        # --- capture UI state -------------------------------------------------
        title = await browser._page.title()
        headings = await browser._page.evaluate("() => Array.from(document.querySelectorAll('h1, h2, h3')).map(h=>h.innerText.trim())")
        elements = await _extract_elements(browser._page)
        # --- build prompts ---------------------------------------------------
        sys_prompt = _system_prompt()
        usr_prompt = _user_prompt(URL, title, headings, elements)
        # --- LLM call --------------------------------------------------------
        try:
            resp: StepResponse = client.step(sys_prompt, usr_prompt)
        except Exception as e:
            print(f"LLM error on step {step_no}: {e}")
            break
        # --- log -------------------------------------------------------------
        screenshot_path = Path(__file__).parent / "tmp_screenshots" / f"elderly_step{step_no}.png"
        await browser.screenshot(str(screenshot_path))
        steps_log.append({
            "step": step_no,
            "thought": resp.persona_thought,
            "action": resp.action,
            "target_id": resp.target_id,
            "text": resp.text,
            "confusion": resp.confusion,
            "friction": resp.friction_note,
            "screenshot": str(screenshot_path),
        })
        # --- stop conditions -------------------------------------------------
        if resp.action in ("give_up", "done"):
            print("Persona finished with action", resp.action)
            break
        if resp.confusion >= CONFUSION_THRESHOLD:
            high_confusion_streak += 1
        else:
            high_confusion_streak = 0
        if high_confusion_streak >= 2:
            print("High confusion streak – stopping.")
            break
        if resp.action == last_action:
            repeat_count += 1
        else:
            repeat_count = 1
            last_action = resp.action
        if repeat_count >= MAX_REPEATS:
            print("Repeated identical action – stopping.")
            break
        # --- perform action --------------------------------------------------
        try:
            await _perform_action(browser, resp)
        except Exception as exc:
            print(f"Failed to perform action {resp.action} on {resp.target_id}: {exc}")
            break
    await browser.close()
    # Save log to JSON for review
    log_path = Path(__file__).parent / "elderly_j2_log.json"
    log_path.write_text(json.dumps(steps_log, indent=2), encoding="utf-8")
    print(f"Step log saved to {log_path}")

if __name__ == "__main__":
    asyncio.run(run_elderly())
