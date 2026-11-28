import os
import hashlib
from pathlib import Path
from typing import List, Dict, Any

from playwright.sync_api import Page

def _element_screenshot(page: Page, selector: str, screenshot_dir: Path, prefix: str) -> str:
    """Capture a screenshot of the element identified by *selector*.
    Returns the absolute path to the saved PNG.
    """
    element = page.query_selector(selector)
    if not element:
        return ""
    url_hash = hashlib.sha256(page.url.encode('utf-8')).hexdigest()[:8]
    filename = f"{prefix}_{url_hash}_{hashlib.sha256(selector.encode('utf-8')).hexdigest()[:8]}.png"
    path = screenshot_dir / filename
    element.screenshot(path=str(path))
    return str(path)

def run_keyboard(page: Page, screenshot_dir: Path, max_tabs: int = 60) -> List[Dict[str, Any]]:
    """Press Tab repeatedly (up to *max_tabs*) and record accessibility issues.
    Returns a list of issue dictionaries following the unified analyzer schema.
    """
    issues: List[Dict[str, Any]] = []
    visited: set = set()
    focus_order: List[Dict[str, Any]] = []

    for i in range(max_tabs):
        # Capture the currently focused element
        element_info = page.evaluate("""
            () => {
                const el = document.activeElement;
                if (!el) return null;
                const selector = el.id ? `#${el.id}` : el.getAttribute('name') ? `[name="${el.getAttribute('name')}"]` : el.tagName.toLowerCase();
                const rect = el.getBoundingClientRect();
                return {
                    selector,
                    bbox: {x: Math.round(rect.x), y: Math.round(rect.y), width: Math.round(rect.width), height: Math.round(rect.height)}
                };
            }
        """)
        if not element_info:
            break
        selector = element_info["selector"]
        if selector in visited:
            # We have looped back to a previously visited element → stop.
            break
        visited.add(selector)
        bbox = element_info["bbox"]
        screenshot_path = _element_screenshot(page, selector, screenshot_dir, f"kbd_{i}")
        focus_order.append({"selector": selector, "bbox": bbox, "screenshot": screenshot_path})
        # Move to next focusable element
        page.keyboard.press('Tab')

    # ---- Analysis -------------------------------------------------------
    # 1. Missing focus indicator
    for entry in focus_order:
        selector = entry["selector"]
        before = page.evaluate(f"document.querySelector('{selector}').style.outline || document.querySelector('{selector}').style.boxShadow")
        # Ensure element is focused to read the focused style
        page.evaluate(f"document.querySelector('{selector}').focus()")
        after = page.evaluate("document.activeElement.style.outline || document.activeElement.style.boxShadow")
        if not after:
            issues.append({
                "source": "keyboard",
                "rule": "missing_focus_indicator",
                "selector": selector,
                "bbox": entry["bbox"],
                "page_url": page.url,
                "screenshot": entry["screenshot"],
                "details": {"before": before, "after": after}
            })
    # 2. Keyboard trap detection (placeholder – real implementation would detect inability to escape a modal)
    # 3. Tab order vs visual order – not implemented here, can be added later.

    return issues
