# backend/analyzers/friction.py
"""Friction analyzer – transforms step‑level friction metadata into issue dicts.
The runner will pass a list of step dictionaries (as stored in the ``steps``
SQLite table) to this function. Each step may contain keys like:

    {
        "step_no": 3,
        "confusion": 0.8,               # float 0‑1 confidence of confusion
        "dead_end": true,
        "repeated_action": true,
        "description": "Clicked \"Proceed\" but nothing happened",
        "url": "http://localhost:5001/v1/checkout",
        "bbox": {"x":10,"y":20,"width":100,"height":30}
    }

The analyzer converts such metadata into the unified issue schema so the
findings engine can merge them with Axe, keyboard and custom issues.
"""

import os
from pathlib import Path
from typing import List, Dict, Any


def _element_screenshot_placeholder(page_url: str, screenshot_dir: Path, prefix: str, step_no: int) -> str:
    """Create a placeholder screenshot file for friction issues.
    In a real implementation we would capture the element from Playwright, but
    for now we generate a tiny empty PNG so the downstream pipeline has a path.
    """
    filename = f"{prefix}_step{step_no}.png"
    path = screenshot_dir / filename
    # Create an empty file if it does not exist
    if not path.is_file():
        path.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\x0cIDATx\xda\x63\x60\x60\x60\x00\x00\x00\x05\x00\x01\xe2!\xbc\x33\x00\x00\x00\x00IEND\xaeB`\x82")
    return str(path)


def run_friction(steps: List[Dict[str, Any]], screenshot_dir: Path) -> List[Dict[str, Any]]:
    """Convert step‑level friction metadata into issue dicts.
    ``steps`` is a list of dictionaries as stored in the ``steps`` table.
    Returns a list of issue dictionaries matching the unified schema.
    """
    issues: List[Dict[str, Any]] = []
    for step in steps:
        step_no = step.get("step_no")
        url = step.get("url")
        bbox = step.get("bbox")
        # Dead end
        if step.get("dead_end"):
            issues.append({
                "source": "friction",
                "rule": "dead_end",
                "selector": "",
                "bbox": bbox,
                "page_url": url,
                "screenshot": _element_screenshot_placeholder(url, screenshot_dir, "friction_deadend", step_no),
                "details": {"step_no": step_no, "description": step.get("description")}
            })
        # Repeated action
        if step.get("repeated_action"):
            issues.append({
                "source": "friction",
                "rule": "repeated_action",
                "selector": "",
                "bbox": bbox,
                "page_url": url,
                "screenshot": _element_screenshot_placeholder(url, screenshot_dir, "friction_repeat", step_no),
                "details": {"step_no": step_no, "description": step.get("description")}
            })
        # High confusion
        if step.get("confusion", 0) >= 0.7:
            issues.append({
                "source": "friction",
                "rule": "high_confusion",
                "selector": "",
                "bbox": bbox,
                "page_url": url,
                "screenshot": _element_screenshot_placeholder(url, screenshot_dir, "friction_confusion", step_no),
                "details": {"step_no": step_no, "confusion": step.get("confusion")}
            })
    return issues
