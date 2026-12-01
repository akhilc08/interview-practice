"""Turns computer-toolset tool_use blocks into browser actions."""
from __future__ import annotations

import base64
import io
import re

from PIL import Image

from .scaling import get_scale_factor, to_viewport

MODIFIERS = {
    "shift": "Shift", "ctrl": "Control", "control": "Control", "alt": "Alt", "option": "Alt",
    "super": "Meta", "meta": "Meta", "cmd": "Meta", "command": "Meta", "win": "Meta",
}
KEY_ALIASES = {
    **MODIFIERS,
    "return": "Enter", "enter": "Enter", "kp_enter": "Enter",
    "esc": "Escape", "escape": "Escape", "tab": "Tab", "space": "Space",
    "backspace": "Backspace", "delete": "Delete", "del": "Delete", "insert": "Insert",
    "home": "Home", "end": "End",
    "pageup": "PageUp", "page_up": "PageUp", "prior": "PageUp",
    "pagedown": "PageDown", "page_down": "PageDown", "next": "PageDown",
    "up": "ArrowUp", "down": "ArrowDown", "left": "ArrowLeft", "right": "ArrowRight",
    "arrowup": "ArrowUp", "arrowdown": "ArrowDown", "arrowleft": "ArrowLeft", "arrowright": "ArrowRight",
}
SCROLL_PX = 100
CLICKS = {
    "left_click": ("left", 1), "right_click": ("right", 1), "middle_click": ("middle", 1),
    "double_click": ("left", 2), "triple_click": ("left", 3),
}


def to_playwright_keys(combo: str) -> str:
    parts = [p.strip() for p in combo.split("+")]
    if not combo or any(not p for p in parts):
        raise ValueError(f"invalid key combo: {combo!r}")
    out = []
    for part in parts:
        low = part.lower()
        if low in KEY_ALIASES:
            out.append(KEY_ALIASES[low])
        elif re.fullmatch(r"f\d{1,2}", low):
            out.append(low.upper())
        else:
            out.append(part)
    return "+".join(out)


def parse_modifiers(text: str | None) -> list[str]:
    if not text:
        return []
    keys = [part.strip().lower() for part in text.split("+")]
    unknown = [k for k in keys if k not in MODIFIERS]
    if unknown:
        raise ValueError(f"unknown modifier(s): {unknown}")
    return (MODIFIERS[k] for k in keys)


def image_block(img: Image.Image) -> dict:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": "image/png",
                   "data": base64.b64encode(buf.getvalue()).decode("ascii")},
    }


def _num(value, what: str, lo: float, hi: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not lo <= value <= hi:
        raise ValueError(f"{what} must be a number in [{lo}, {hi}], got {value!r}")
    return value


class ComputerExecutor:
    def __init__(self, browser):
        self.browser = browser
        self.dpr = browser.dpr
        dev_w, dev_h = browser.width, browser.height
        self.scale = get_scale_factor(dev_w, dev_h)
        self.image_size = (int(dev_w * self.scale), int(dev_h * self.scale))

    # ------------------------------------------------------------ helpers
    def _point(self, coord, what: str = "coordinate") -> tuple[float, float]:
        if not isinstance(coord, (list, tuple)) or len(coord) != 2:
            raise ValueError(f"{what} must be [x, y], got {coord!r}")
        x = _num(coord[0], f"{what}[0]", 0, self.browser.width - 1)
        y = _num(coord[1], f"{what}[1]", 0, self.browser.height - 1)
        return to_viewport(x, y, self.scale, self.dpr)

    def _capture(self) -> Image.Image:
        return Image.open(io.BytesIO(self.browser.screenshot())).convert("RGB")

    def screenshot_block(self) -> dict:
        img = self._capture()
        if img.size != self.image_size:
            img = img.resize(self.image_size, Image.LANCZOS)
        return image_block(img)

    def execute(self, name: str, tool_input: dict) -> str | list[dict]:
        handler = getattr(self, f"_do_{name}", None)
        if handler is None:
            raise ValueError(f"unknown computer action: {name!r}")
        return handler(tool_input or {})

    # ------------------------------------------------------------ actions
    def _do_screenshot(self, _inp):
        return [self.screenshot_block()]

    def _do_zoom(self, inp):
        region = inp.get("region")
        if not isinstance(region, (list, tuple)) or len(region) != 4:
            raise ValueError(f"region must be [x0, y0, x1, y1], got {region!r}")
        x0, y0 = self._point(region[:2], "region")
        x1, y1 = self._point(region[2:], "region")
        if x0 >= x1 or y0 >= y1:
            raise ValueError("region must have x0 < x1 and y0 < y1")
        d = self.dpr
        crop = self._capture().crop((int(x0 * d), int(y0 * d), int(x1 * d), int(y1 * d)))
        scale = get_scale_factor(*crop.size)
        if scale < 1.0:
            crop = crop.resize((int(crop.width * scale), int(crop.height * scale)), Image.LANCZOS)
        return [image_block(crop)]

    def _click(self, name, inp):
        button, clicks = CLICKS[name]
        coord = inp.pop("coordinate", None)
        x, y = self._point(coord) if coord is not None else self.browser.cursor
        self.browser.click(x, y, button=button, clicks=clicks, modifiers=parse_modifiers(inp.get("text")))
        return "OK"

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

    def _do_left_click_drag(self, inp):
        x0, y0 = self._point(inp.get("start_coordinate"), "start_coordinate")
        x1, y1 = self._point(inp.get("coordinate"))
        self.browser.drag(x0, y0, x1, y1, modifiers=parse_modifiers(inp.get("text")))
        return "OK"

    def _do_mouse_move(self, inp):
        self.browser.move(*self._point(inp.get("coordinate")))
        return "OK"

    def _do_left_mouse_down(self, _inp):
        self.browser.mouse_down()
        return "OK"

    def _do_left_mouse_up(self, _inp):
        self.browser.mouse_up()
        return "OK"

    def _do_cursor_position(self, _inp):
        x, y = self.browser.cursor
        f = self.dpr * self.scale
        return f"X={round(x * f)}, Y={round(y * f)}"

    def _do_scroll(self, inp):
        direction = inp.get("scroll_direction")
        amount = _num(inp.get("scroll_amount"), "scroll_amount", 0, 100)
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}.get(direction, (None, None))
        if dx is None:
            raise ValueError(f"scroll_direction must be up/down/left/right, got {direction!r}")
        x, y = self._point(inp["coordinate"]) if inp.get("coordinate") is not None else self.browser.cursor
        self.browser.scroll(x, y, dx * amount * SCROLL_PX, dy * amount * SCROLL_PX,
                            modifiers=parse_modifiers(inp.get("text")))
        return "OK"

    def _do_type(self, inp):
        text = inp.get("text")
        if not isinstance(text, str):
            raise ValueError("type requires a text string")
        self.browser.type_text(text)
        return "OK"

    def _do_key(self, inp):
        repeat = int(_num(inp.get("repeat", 1), "repeat", 1, 100))
        self.browser.press(to_playwright_keys(inp.get("text") or ""), repeat=repeat)
        return "OK"

    def _do_hold_key(self, inp):
        keys = to_playwright_keys(inp.get("text") or "").split("+")
        self.browser.hold(keys, _num(inp.get("duration"), "duration", 0, 300))
        return "OK"

    def _do_wait(self, inp):
        self.browser.wait(_num(inp.get("duration"), "duration", 0, 300))
        return "OK"
