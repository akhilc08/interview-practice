import importlib
import io
import types
from pathlib import Path

import pytest
from PIL import Image

from harness.fake_claude import decode_image_block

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
