"""Level 1: screenshot limits and coordinate mapping (pure functions, no browser)."""
import pytest


def test_visual_tokens_uses_28px_patches(impl):
    assert impl.scaling.visual_tokens(1280, 800) == 46 * 29
    assert impl.scaling.visual_tokens(28, 28) == 1
    assert impl.scaling.visual_tokens(29, 28) == 2


def test_small_screen_is_not_scaled(impl):
    assert impl.scaling.get_scale_factor(1280, 800) == 1.0
    assert impl.scaling.scaled_size(1024, 768) == (1024, 768)


@pytest.mark.parametrize("w,h", [(2560, 1600), (2560, 1440), (1920, 1080 * 2), (3000, 3000)])
def test_large_screen_is_scaled_within_limits(impl, w, h):
    sw, sh = impl.scaling.scaled_size(w, h)
    assert max(sw, sh) <= 2576
    assert impl.scaling.visual_tokens(sw, sh) <= 4784
    # do not throw away more resolution than needed
    assert impl.scaling.visual_tokens(sw, sh) >= 4784 * 0.9


def test_long_edge_limit(impl):
    sw, sh = impl.scaling.scaled_size(5000, 400)
    assert sw <= 2576 and sw >= 2500
    assert abs(sw / sh - 5000 / 400) < 0.1


def test_scale_factor_never_upscales(impl):
    assert impl.scaling.get_scale_factor(200, 100) == 1.0


def test_to_viewport_identity(impl):
    assert impl.scaling.to_viewport(10, 20, 1.0, 1) == pytest.approx((10, 20))


def test_to_viewport_undoes_scale_and_dpr(impl):
    # a 2x Retina screen downscaled to 80%: image (400, 240) is CSS (250, 150)
    assert impl.scaling.to_viewport(400, 240, 0.8, 2) == pytest.approx((250, 150))
