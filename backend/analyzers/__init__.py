# backend/analyzers/__init__.py
"""Package for deterministic analyzers used during a PersonaX run.
Each analyzer receives a Playwright ``page`` object, the current URL, and a
path where screenshots may be stored. They return a list of dictionaries with
the unified schema:

```
{
    "source": "axe" | "keyboard" | "custom" | "friction",
    "rule": str,               # rule identifier or short name
    "selector": str,           # CSS selector of the element
    "bbox": {"x": int, "y": int, "width": int, "height": int},
    "page_url": str,
    "screenshot": str,         # absolute path to element‑highlighted screenshot
    "details": dict            # raw details from the underlying tool
}
```
"""

__all__ = ["axe", "keyboard", "custom", "friction"]
