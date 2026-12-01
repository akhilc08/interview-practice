"""Given: a thin Playwright wrapper. Every coordinate here is in CSS (viewport) pixels."""
from __future__ import annotations

import time
from contextlib import contextmanager

from playwright.sync_api import sync_playwright


class Browser:
    def __init__(self, width: int = 1280, height: int = 800, device_scale_factor: float = 1.0,
                 headless: bool = True):
        self.width = width
        self.height = height
        self.dpr = device_scale_factor
        self.headless = headless
        self.cursor: tuple[float, float] = (0.0, 0.0)  # last known mouse position, CSS px
        self.page = None
        self._pw = None
        self._browser = None

    def start(self, url: str) -> None:
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(headless=self.headless)
        context = self._browser.new_context(
            viewport={"width": self.width, "height": self.height},
            device_scale_factor=self.dpr,
        )
        self.page = context.new_page()
        self.page.goto(url, wait_until="load")

    def close(self) -> None:
        if self._browser:
            self._browser.close()
        if self._pw:
            self._pw.stop()
        self._browser = self._pw = self.page = None

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def screenshot(self) -> bytes:
        """PNG bytes at device resolution (CSS size * dpr)."""
        return self.page.screenshot(type="png")

    # Input methods. You don't need to change these; read them so you know what
    # each Claude action turns into in the browser.

    def move(self, x: float, y: float) -> None:
        self.page.mouse.move(x, y)
        self.cursor = (x, y)

    def click(self, x: float, y: float, button: str = "left", clicks: int = 1,
              modifiers: list[str] = ()) -> None:
        """modifiers are Playwright key names such as "Shift" or "Control", held during the click."""
        with self._held(modifiers):
            self.page.mouse.click(x, y, button=button, click_count=clicks)
        self.cursor = (x, y)
        self._settle()

    def mouse_down(self) -> None:
        self.page.mouse.down()

    def mouse_up(self) -> None:
        self.page.mouse.up()
        self._settle()

    def drag(self, x0: float, y0: float, x1: float, y1: float, modifiers: list[str] = ()) -> None:
        with self._held(modifiers):
            self.page.mouse.move(x0, y0)
            self.page.mouse.down()
            self.page.mouse.move(x1, y1, steps=10)
            self.page.mouse.up()
        self.cursor = (x1, y1)
        self._settle()

    def type_text(self, text: str) -> None:
        # keyboard.type takes any text; keyboard.press takes a single key name.
        self.page.keyboard.type(text)
        self._settle()

    def press(self, keys: str, repeat: int = 1) -> None:
        """keys is already in Playwright form, e.g. "Control+Shift+K" or "Enter"."""
        for _ in range(repeat):
            self.page.keyboard.press(keys)
        self._settle()

    def hold(self, keys: list[str], seconds: float) -> None:
        with self._held(keys):
            time.sleep(seconds)

    def scroll(self, x: float, y: float, dx: float, dy: float, modifiers: list[str] = ()) -> None:
        """Wheel scroll by (dx, dy) CSS px with the mouse at (x, y). Positive dy scrolls down."""
        self.move(x, y)
        with self._held(modifiers):
            self.page.mouse.wheel(dx, dy)
        self.page.wait_for_timeout(150)  # wheel scrolling is async

    def wait(self, seconds: float) -> None:
        time.sleep(seconds)

    @contextmanager
    def _held(self, keys):
        for k in keys:
            self.page.keyboard.down(k)
        try:
            yield
        finally:
            for k in reversed(list(keys)):
                self.page.keyboard.up(k)

    def _settle(self) -> None:
        """Give a navigation triggered by the action a moment to finish."""
        try:
            self.page.wait_for_load_state("load", timeout=3000)
        except Exception:
            pass
