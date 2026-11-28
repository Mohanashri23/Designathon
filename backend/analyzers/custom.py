# backend/analyzers/custom.py
"""Custom accessibility and UX checks that are not covered by axe.
Each function receives a Playwright ``page`` and the directory where screenshots
should be saved. They return a list of issue dictionaries matching the schema
defined in ``backend.analyzers.__init__``.
"""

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


def _check_font_size(page: Page, screenshot_dir: Path) -> List[Dict[str, Any]]:
    """Identify text elements with a computed font‑size < 14px.
    Returns issue dicts for each offending element.
    """
    issues: List[Dict[str, Any]] = []
    # Query all visible text nodes (simplified: all elements with computed font-size)
    nodes = page.eval_on_selector_all(
        "*",
        "els => els.map(el => ({
            selector: el.id ? `#${el.id}` : el.getAttribute('class') ? `.${el.className.split(' ').join('.')}` : el.tagName.toLowerCase(),
            fontSize: parseFloat(window.getComputedStyle(el).fontSize)
        }))"
    )
    for node in nodes:
        if node["fontSize"] < 14:
            selector = node["selector"]
            screenshot_path = _element_screenshot(page, selector, screenshot_dir, "font")
            issues.append({
                "source": "custom",
                "rule": "small_font_size",
                "selector": selector,
                "bbox": None,
                "page_url": page.url,
                "screenshot": screenshot_path,
                "details": {"fontSize": node["fontSize"]}
            })
    return issues


def _check_tap_targets(page: Page, screenshot_dir: Path) -> List[Dict[str, Any]]:
    """Find interactive elements whose clickable area is smaller than 44×44px.
    """
    issues: List[Dict[str, Any]] = []
    interactive = page.eval_on_selector_all(
        "a, button, input, textarea, select, [role='button']",
        "els => els.map(el => ({
            selector: el.id ? `#${el.id}` : el.getAttribute('class') ? `.${el.className.split(' ').join('.')}` : el.tagName.toLowerCase(),
            rect: el.getBoundingClientRect()
        }))"
    )
    for item in interactive:
        rect = item["rect"]
        if rect["width"] < 44 or rect["height"] < 44:
            selector = item["selector"]
            screenshot_path = _element_screenshot(page, selector, screenshot_dir, "tap")
            issues.append({
                "source": "custom",
                "rule": "small_tap_target",
                "selector": selector,
                "bbox": {"x": int(rect["x"]), "y": int(rect["y"]), "width": int(rect["width"]), "height": int(rect["height"] )},
                "page_url": page.url,
                "screenshot": screenshot_path,
                "details": {"width": rect["width"], "height": rect["height"]}
            })
    return issues


def _check_placeholder_only_inputs(page: Page, screenshot_dir: Path) -> List[Dict[str, Any]]:
    """Detect <input> or <textarea> elements that have no <label> and rely only on a placeholder.
    """
    issues: List[Dict[str, Any]] = []
    inputs = page.eval_on_selector_all(
        "input[placeholder], textarea[placeholder]",
        "els => els.map(el => ({
            selector: el.id ? `#${el.id}` : el.getAttribute('class') ? `.${el.className.split(' ').join('.')}` : el.tagName.toLowerCase(),
            placeholder: el.getAttribute('placeholder')
        }))"
    )
    for inp in inputs:
        # Check for an associated <label> via for/id or wrapping
        has_label = page.evaluate(
            f"document.querySelector('{inp['selector']}').closest('label') !== null || !!document.querySelector('label[for="{inp['selector'].replace('#','')}"]')"
        )
        if not has_label:
            screenshot_path = _element_screenshot(page, inp["selector"], screenshot_dir, "placeholder")
            issues.append({
                "source": "custom",
                "rule": "placeholder_only_input",
                "selector": inp["selector"],
                "bbox": None,
                "page_url": page.url,
                "screenshot": screenshot_path,
                "details": {"placeholder": inp["placeholder"]}
            })
    return issues


def _check_icon_only_buttons(page: Page, screenshot_dir: Path) -> List[Dict[str, Any]]:
    """Find button‑like elements that contain only an <svg>/<i> and lack an accessible name.
    """
    issues: List[Dict[str, Any]] = []
    candidates = page.eval_on_selector_all(
        "button, a[role='button']",
        "els => els.filter(el => el.textContent.trim() === '' && el.querySelector('svg,i')).map(el => ({
            selector: el.id ? `#${el.id}` : el.getAttribute('class') ? `.${el.className.split(' ').join('.')}` : el.tagName.toLowerCase()
        }))"
    )
    for cand in candidates:
        # Check for aria-label or aria-labelledby
        has_name = page.evaluate(
            f"document.querySelector('{cand['selector']}').hasAttribute('aria-label') || document.querySelector('{cand['selector']}').hasAttribute('aria-labelledby')"
        )
        if not has_name:
            screenshot_path = _element_screenshot(page, cand["selector"], screenshot_dir, "iconBtn")
            issues.append({
                "source": "custom",
                "rule": "icon_button_missing_name",
                "selector": cand["selector"],
                "bbox": None,
                "page_url": page.url,
                "screenshot": screenshot_path,
                "details": {}
            })
    return issues


def run_custom(page: Page, screenshot_dir: Path) -> List[Dict[str, Any]]:
    """Execute all custom checks and aggregate the results.
    """
    all_issues: List[Dict[str, Any]] = []
    all_issues.extend(_check_font_size(page, screenshot_dir))
    all_issues.extend(_check_tap_targets(page, screenshot_dir))
    all_issues.extend(_check_placeholder_only_inputs(page, screenshot_dir))
    all_issues.extend(_check_icon_only_buttons(page, screenshot_dir))
    return all_issues
