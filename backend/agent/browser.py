"""
browser.py — Playwright browser controller (Phase 3).

Provides async helpers for navigation, screenshot capture,
clickable-element extraction, and clean teardown.
"""
import os
from pathlib import Path
from playwright.async_api import async_playwright, Browser, Page


class BrowserController:
    """
    Wraps a Playwright Chromium browser instance.
    Provides helpers for navigation, screenshot capture, element interaction,
    and accessibility tree extraction.
    """

    def __init__(self, headless: bool = True, timeout_ms: int = 30_000):
        self.headless = headless
        self.timeout_ms = timeout_ms
        self._playwright = None
        self._browser: Browser = None
        self._page: Page = None

    async def start(self):
        """Launch the browser."""
        self._playwright = await async_playwright().start()
        self._browser = await self._playwright.chromium.launch(headless=self.headless)
        context = await self._browser.new_context(
            viewport={"width": 1280, "height": 800}
        )
        self._page = await context.new_page()
        self._page.set_default_timeout(self.timeout_ms)

    async def goto(self, url: str):
        """Navigate to *url* and wait until DOM is loaded."""
        await self._page.goto(url, wait_until="domcontentloaded", timeout=self.timeout_ms)

    async def screenshot(self, path: str) -> Path:
        """Capture a full-page screenshot and save to *path*."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        await self._page.screenshot(path=str(p), full_page=True)
        return p

    async def get_clickable_elements(self) -> list[dict]:
        """Return a list of visible interactive elements on the current page."""
        elements = await self._page.evaluate("""() => {
            const selector = 'a, button, input, select, textarea, [role="button"], [role="link"], label';
            const els = Array.from(document.querySelectorAll(selector));
            return els
                .filter(el => {
                    const r = el.getBoundingClientRect();
                    return r.width > 0 && r.height > 0;
                })
                .slice(0, 30)
                .map(el => ({
                    tag: el.tagName.toLowerCase(),
                    type: el.type || null,
                    text: (el.innerText || el.value || el.placeholder || el.getAttribute('aria-label') || '').trim().slice(0, 80),
                    id: el.id || null,
                    name: el.name || null,
                }));
        }""")
        return elements

    async def get_page_text(self) -> str:
        """Return visible body text (truncated to 2000 chars)."""
        text = await self._page.evaluate("() => document.body.innerText")
        return text[:2000]

    async def close(self):
        """Close browser and Playwright."""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
