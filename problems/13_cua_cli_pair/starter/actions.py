"""ComputerExecutor: turns Claude's tool_use blocks into Browser calls. Lessons 4-7.

Claude sends one tool_use block per action, e.g.
    {"type": "tool_use", "id": "toolu_...", "name": "left_click",
     "toolset_name": "computer", "input": {"coordinate": [512, 384]}}

execute("left_click", {"coordinate": [512, 384]}) looks up the method `_do_left_click`
and calls it with the input dict. Each _do_ method returns "OK", a text answer
("X=.., Y=.." for cursor_position), or a list of image blocks (screenshot, zoom).
Raise ValueError for bad input; the loop turns any exception into an error result.

Coordinates arrive in SCREENSHOT pixels. Browser methods take CSS pixels.
"""
from __future__ import annotations

import base64
import io

from PIL import Image

from .scaling import get_scale_factor, to_viewport

# Claude's modifier names -> Playwright's. Keys are lowercase.
MODIFIERS = {
    "shift": "Shift", "ctrl": "Control", "control": "Control", "alt": "Alt", "option": "Alt",
    "super": "Meta", "meta": "Meta", "cmd": "Meta", "command": "Meta", "win": "Meta",
}

# Claude's key names (xdotool style) -> Playwright's. Keys are lowercase.
KEY_ALIASES = {
    **MODIFIERS,
    "return": "Enter", "enter": "Enter", "kp_enter": "Enter",
    "esc": "Escape", "escape": "Escape", "tab": "Tab", "space": "Space",
    "backspace": "Backspace", "delete": "Delete", "del": "Delete", "insert": "Insert",
    "home": "Home", "end": "End",
    "pageup": "PageUp", "page_up": "PageUp", "prior": "PageUp",
    "pagedown": "PageDown", "page_down": "PageDown", "next": "PageDown",
    "up": "ArrowUp", "down": "ArrowDown", "left": "ArrowLeft", "right": "ArrowRight",
}

# click action -> (Playwright button, click count)
CLICKS = {
    "left_click": ("left", 1), "right_click": ("right", 1), "middle_click": ("middle", 1),
    "double_click": ("left", 2), "triple_click": ("left", 3),
}

SCROLL_PX = 100  # CSS pixels per scroll "click"


def to_playwright_keys(combo: str) -> str:
    """Lesson 6. "ctrl+Return" -> "Control+Enter", "Page_Down" -> "PageDown", "a" -> "a"."""
    raise NotImplementedError("Lesson 6")


def parse_modifiers(text: str | None) -> list[str]:
    """Lesson 5. None or "" -> [], "shift" -> ["Shift"], "ctrl+shift" -> ["Control", "Shift"]."""
    raise NotImplementedError("Lesson 5")


class ComputerExecutor:
    def __init__(self, browser):
        self.browser = browser
        # Lesson 4: set these from browser.width, browser.height and browser.dpr
        self.dpr = browser.dpr
        self.scale = 1.0          # how much screenshots are shrunk (scaling.get_scale_factor)
        self.image_size = (0, 0)  # (w, h) of the screenshots Claude sees

    def execute(self, name: str, tool_input: dict) -> str | list[dict]:
        handler = getattr(self, f"_do_{name}", None)
        if handler is None:
            raise ValueError(f"unknown computer action: {name!r}")
        return handler(tool_input or {})

    # ------------------------------------------------------------ Lesson 4: screenshots

    def screenshot_block(self) -> dict:
        """The current page as a base64 PNG image block, resized to self.image_size."""
        raise NotImplementedError("Lesson 4")

    def _do_screenshot(self, inp):
        raise NotImplementedError("Lesson 4")

    # ------------------------------------------------------------ Lesson 5: the mouse

    def _point(self, coord) -> tuple[float, float]:
        """Validate a screenshot-pixel [x, y] and convert it to CSS pixels. Raise ValueError if bad."""
        raise NotImplementedError("Lesson 5")

    def _click(self, name, inp):
        """Shared by all five click actions. Look up (button, clicks) in CLICKS."""
        raise NotImplementedError("Lesson 5")

    def _do_left_click(self, inp):
        return self._click("left_click", inp)

    def _do_right_click(self, inp):
        return self._click("right_click", inp)

    def _do_middle_click(self, inp):
        return self._click("middle_click", inp)

    def _do_double_click(self, inp):
        return self._click("double_click", inp)

    def _do_triple_click(self, inp):
        return self._click("triple_click", inp)

    def _do_mouse_move(self, inp):
        raise NotImplementedError("Lesson 5")

    # ------------------------------------------------------------ Lesson 6: the keyboard

    def _do_type(self, inp):
        raise NotImplementedError("Lesson 6")

    def _do_key(self, inp):
        raise NotImplementedError("Lesson 6")

    def _do_hold_key(self, inp):
        raise NotImplementedError("Lesson 6")

    # ------------------------------------------------------------ Lesson 7: everything else

    def _do_scroll(self, inp):
        raise NotImplementedError("Lesson 7")

    def _do_left_click_drag(self, inp):
        raise NotImplementedError("Lesson 7")

    def _do_left_mouse_down(self, inp):
        raise NotImplementedError("Lesson 7")

    def _do_left_mouse_up(self, inp):
        raise NotImplementedError("Lesson 7")

    def _do_cursor_position(self, inp):
        raise NotImplementedError("Lesson 7")

    def _do_zoom(self, inp):
        raise NotImplementedError("Lesson 7")

    def _do_wait(self, inp):
        raise NotImplementedError("Lesson 7")
