import base64
import importlib
import io
import types
from pathlib import Path

import pytest
from PIL import Image

from harness.fake_claude import FakeClaude, decode_image_block

SITE = Path(__file__).resolve().parents[1] / "harness" / "site" / "index.html"
MODULES = ["scaling", "browser", "actions", "model", "loop", "cli"]


@pytest.fixture(scope="session")
def impl(request):
    name = request.config.getoption("--impl")
    return types.SimpleNamespace(**{m: importlib.import_module(f"{name}.{m}") for m in MODULES})


@pytest.fixture
def site_url():
    return SITE.as_uri()


@pytest.fixture
def make_browser(impl, site_url):
    opened = []

    def make(width=1280, height=800, dpr=1.0):
        b = impl.browser.Browser(width=width, height=height, device_scale_factor=dpr, headless=True)
        opened.append(b)
        b.start(site_url)
        return b

    yield make
    for b in opened:
        b.close()


@pytest.fixture
def make_executor(impl, make_browser):
    def make(**kw):
        browser = make_browser(**kw)
        return impl.actions.ComputerExecutor(browser), browser
    return make


# ---------------------------------------------------------------- loop helpers (lessons 1-3)

def tiny_png_block():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "white").save(buf, format="PNG")
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                        "data": base64.b64encode(buf.getvalue()).decode()}}


class FakeExecutor:
    """Stands in for ComputerExecutor so the loop can be tested without a browser.

    Every action returns "OK", except screenshot/zoom (an image) and names in fail_on (raise).
    """

    def __init__(self, fail_on=()):
        self.calls = []
        self.fail_on = set(fail_on)

    def screenshot_block(self):
        return tiny_png_block()

    def execute(self, name, tool_input):
        self.calls.append(name)
        if name in self.fail_on:
            raise RuntimeError(f"{name} exploded")
        if name in ("screenshot", "zoom"):
            return [self.screenshot_block()]
        return "OK"


def run(impl, script, executor=None, **kw):
    """Run impl.loop.run_agent against a scripted FakeClaude. Returns (result, fake, executor)."""
    fake = FakeClaude(script)
    executor = executor or FakeExecutor()
    result = impl.loop.run_agent(fake, "Sign in as alice", executor, system="sys", **kw)
    return result, fake, executor


# ---------------------------------------------------------------- browser helpers (lessons 4-8)

def decode_png(block) -> Image.Image:
    """Decode an image block, validating it the same way the API does."""
    assert isinstance(block, dict) and block.get("type") == "image", f"expected an image block, got {block!r}"
    raw, media_type = decode_image_block(block)
    assert media_type == "image/png", f"expected a PNG screenshot, got {media_type}"
    return Image.open(io.BytesIO(raw))


def center(page, selector):
    box = page.locator(selector).bounding_box()
    return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2


def to_image(css_xy, image_size, viewport_width):
    """CSS pixel -> screenshot pixel, computed from what the model actually saw."""
    f = image_size[0] / viewport_width
    return [round(css_xy[0] * f), round(css_xy[1] * f)]


def events(page, kind=None):
    evs = page.evaluate("window.__events")
    return [e for e in evs if kind is None or e["type"] == kind]
