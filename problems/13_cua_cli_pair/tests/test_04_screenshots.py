"""Lesson 4: screenshots (size limits, scaling, and the image block)."""
import pytest

from conftest import decode_png

# ------------------------------------------------------------------ scaling.py (pure math)


def test_visual_tokens_uses_28px_patches(impl):
    assert impl.scaling.visual_tokens(1280, 800) == 46 * 29
    assert impl.scaling.visual_tokens(28, 28) == 1
    assert impl.scaling.visual_tokens(29, 28) == 2, "a partly filled 28px tile still counts as a whole tile"


def test_small_screen_is_not_scaled(impl):
    assert impl.scaling.get_scale_factor(1280, 800) == 1.0, "1280x800 already fits, so don't shrink it"
    assert impl.scaling.scaled_size(1024, 768) == (1024, 768)


def test_scale_factor_never_upscales(impl):
    assert impl.scaling.get_scale_factor(200, 100) == 1.0


@pytest.mark.parametrize("w,h", [(2560, 1600), (2560, 1440), (1920, 1080 * 2), (3000, 3000)])
def test_large_screen_is_scaled_within_limits(impl, w, h):
    sw, sh = impl.scaling.scaled_size(w, h)
    tokens = impl.scaling.visual_tokens(sw, sh)
    assert max(sw, sh) <= 2576, f"{w}x{h} scaled to {sw}x{sh}: long edge is over 2576"
    assert tokens <= 4784, f"{w}x{h} scaled to {sw}x{sh} = {tokens} tokens, over 4784"
    assert tokens >= 4784 * 0.9, \
        f"{w}x{h} scaled to {sw}x{sh} = {tokens} tokens: shrunk more than needed (want at least 90% of 4784)"


def test_long_edge_limit(impl):
    sw, sh = impl.scaling.scaled_size(5000, 400)
    assert 2500 <= sw <= 2576, f"5000x400 scaled to {sw}x{sh}; the long edge should end up just under 2576"
    assert abs(sw / sh - 5000 / 400) < 0.1, "keep the aspect ratio"


def test_to_viewport_identity(impl):
    assert impl.scaling.to_viewport(10, 20, 1.0, 1) == pytest.approx((10, 20))


def test_to_viewport_undoes_scale_and_dpr(impl):
    # Retina (dpr 2), screenshot shrunk to 80%: image (400, 240) -> device (500, 300) -> CSS (250, 150)
    assert impl.scaling.to_viewport(400, 240, 0.8, 2) == pytest.approx((250, 150))


# ------------------------------------------------------------------ ComputerExecutor screenshots


def test_image_size_without_scaling(make_executor):
    ex, _ = make_executor()
    assert tuple(ex.image_size) == (1280, 800), "a 1280x800 viewport at dpr 1 needs no scaling"


def test_image_size_on_retina(make_executor, impl):
    ex, _ = make_executor(dpr=2)
    assert tuple(ex.image_size) == impl.scaling.scaled_size(2560, 1600), \
        "at dpr 2 the device screenshot is 2560x1600, so image_size is scaled_size(2560, 1600)"


def test_screenshot_block_is_a_png_image_block(make_executor):
    ex, _ = make_executor()
    block = ex.screenshot_block()
    assert isinstance(block["source"]["data"], str), "data must be a base64 *string*, not bytes"
    assert decode_png(block).size == (1280, 800)


def test_retina_screenshot_is_resized_to_image_size(make_executor):
    ex, _ = make_executor(dpr=2)
    w, h = decode_png(ex.screenshot_block()).size
    assert (w, h) == tuple(ex.image_size), f"screenshot is {w}x{h} but image_size is {ex.image_size}"
    assert ((w + 27) // 28) * ((h + 27) // 28) <= 4784


def test_execute_screenshot_returns_a_list_with_the_block(make_executor):
    ex, _ = make_executor()
    out = ex.execute("screenshot", {})
    assert isinstance(out, list) and len(out) == 1, "screenshot returns [image_block]"
    assert decode_png(out[0]).size == (1280, 800)


def test_unknown_action_raises(make_executor):
    ex, _ = make_executor()
    with pytest.raises(ValueError):
        ex.execute("teleport", {})
