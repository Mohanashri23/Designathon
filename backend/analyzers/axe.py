import os
import json
import hashlib
from pathlib import Path
from typing import List, Dict, Any

from playwright.sync_api import Page, sync_playwright

# Helper to save a screenshot of a specific element (by selector) and return the file path.
def _element_screenshot(page: Page, selector: str, screenshot_dir: Path, prefix: str) -> str:
    element = page.query_selector(selector)
    if not element:
        return ""
    # Compute a hash to make filename unique per selector + page URL
    url_hash = hashlib.sha256(page.url.encode('utf-8')).hexdigest()[:8]
    filename = f"{prefix}_{url_hash}_{hashlib.sha256(selector.encode('utf-8')).hexdigest()[:8]}.png"
    path = screenshot_dir / filename
    element.screenshot(path=str(path))
    return str(path)


def run_axe(page: Page, screenshot_dir: Path) -> List[Dict[str, Any]]:
    """Inject axe‑core and return a list of violation dicts.
    Each dict follows the unified schema defined in ``backend.analyzers``.
    """
    # Path to bundled axe.min.js – we copy it into the repo at backend/static/axe.min.js
    axe_path = Path(__file__).parent.parent / "static" / "axe.min.js"
    if not axe_path.is_file():
        raise FileNotFoundError(f"axe core not found at {axe_path}")
    # Read the script content and evaluate it in the page
    with open(axe_path, "r", encoding="utf-8") as f:
        axe_script = f.read()
    page.evaluate(axe_script)
    # Run axe
    result = page.evaluate("async () => { return await axe.run(); }")
    violations = result.get("violations", [])
    issues: List[Dict[str, Any]] = []
    for v in violations:
        rule_id = v.get("id")
        impact = v.get("impact")
        wcag_tags = v.get("tags", [])
        for node in v.get("nodes", []):
            selector = node.get("target", [""])[0]
            # Compute bbox via the element's DOMRect
            bbox = page.evaluate(
                f"() => {{ const el = document.querySelector('{selector}'); if (!el) return null; const rect = el.getBoundingClientRect(); return {{x: Math.round(rect.x), y: Math.round(rect.y), width: Math.round(rect.width), height: Math.round(rect.height)}}; }}"
            )
            screenshot_path = _element_screenshot(page, selector, screenshot_dir, "axe")
            issues.append({
                "source": "axe",
                "rule": rule_id,
                "selector": selector,
                "bbox": bbox,
                "page_url": page.url,
                "screenshot": screenshot_path,
                "details": {
                    "impact": impact,
                    "wcag_tags": wcag_tags,
                    "help": v.get("help"),
                    "description": v.get("description"),
                    "failure_summary": node.get("failureSummary"),
                },
            })
    return issues
