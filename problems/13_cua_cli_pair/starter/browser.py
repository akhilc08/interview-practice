"""Level 2: a thin Playwright wrapper. Every coordinate here is in CSS (viewport) pixels."""
from __future__ import annotations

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

    # TODO: implement the input methods below with page.mouse / page.keyboard.

    def move(self, x: float, y: float) -> None:
        raise NotImplementedError

    def click(self, x: float, y: float, button: str = "left", clicks: int = 1,
              modifiers: list[str] = ()) -> None:
        """modifiers are Playwright key names such as "Shift" or "Control", held during the click."""
        raise NotImplementedError

    def mouse_down(self) -> None:
        raise NotImplementedError

    def mouse_up(self) -> None:
        raise NotImplementedError

    def drag(self, x0: float, y0: float, x1: float, y1: float, modifiers: list[str] = ()) -> None:
        raise NotImplementedError

    def type_text(self, text: str) -> None:
        raise NotImplementedError

    def press(self, keys: str, repeat: int = 1) -> None:
        """keys is already in Playwright form, e.g. "Control+Shift+K" or "Enter"."""
        raise NotImplementedError

    def hold(self, keys: list[str], seconds: float) -> None:
        raise NotImplementedError

    def scroll(self, x: float, y: float, dx: float, dy: float, modifiers: list[str] = ()) -> None:
        """Wheel scroll by (dx, dy) CSS px with the mouse at (x, y)."""
        raise NotImplementedError

    def wait(self, seconds: float) -> None:
        raise NotImplementedError
