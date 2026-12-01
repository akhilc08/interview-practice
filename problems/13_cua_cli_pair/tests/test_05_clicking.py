"""Lesson 5: clicking (screenshot pixels -> CSS pixels)."""
import pytest

from conftest import center, decode_png, events, to_image


def test_left_click_hits_the_target(make_executor):
    ex, b = make_executor()
    size = decode_png(ex.screenshot_block()).size
    ex.execute("left_click", {"coordinate": to_image(center(b.page, "#corner"), size, 1280)})
    clicks = events(b.page, "click")
    assert [e["id"] for e in clicks] == ["corner"], f"expected one click on #corner, page saw {clicks}"


@pytest.mark.parametrize("dpr", [1, 2])
def test_click_lands_on_far_corner_button_at_any_dpr(make_executor, dpr):
    ex, b = make_executor(width=1440, height=900, dpr=dpr)
    size = decode_png(ex.screenshot_block()).size
    target_css = center(b.page, "#corner")
    ex.execute("left_click", {"coordinate": to_image(target_css, size, 1440)})
    clicks = events(b.page, "click")
    landed = [(round(e["x"]), round(e["y"])) for e in clicks]
    assert [e["id"] for e in clicks] == ["corner"], \
        f"dpr={dpr}: #corner is at CSS {tuple(map(round, target_css))}, but the click landed at CSS {landed}"


def test_mouse_move_updates_the_cursor(make_executor):
    ex, b = make_executor()
    ex.execute("mouse_move", {"coordinate": [300, 200]})
    assert tuple(b.cursor) == pytest.approx((300, 200))


def test_click_with_modifier(make_executor):
    ex, b = make_executor()
    ex.execute("left_click", {"coordinate": list(map(round, center(b.page, "#corner"))), "text": "shift"})
    [click] = events(b.page, "click")
    assert click["shift"] is True, "`text` on a click names modifier keys to hold, e.g. 'shift' or 'ctrl+shift'"


def test_modifiers_are_released_after_the_click(make_executor):
    ex, b = make_executor()
    xy = list(map(round, center(b.page, "#corner")))
    ex.execute("left_click", {"coordinate": xy, "text": "shift"})
    ex.execute("left_click", {"coordinate": xy})
    first, second = events(b.page, "click")
    assert first["shift"] is True
    assert second["shift"] is False, "Shift is still held after the shift-click; modifiers must be released"


def test_double_and_right_click(make_executor):
    ex, b = make_executor()
    xy = list(map(round, center(b.page, "#corner")))
    ex.execute("double_click", {"coordinate": xy})
    ex.execute("right_click", {"coordinate": xy})
    assert events(b.page, "dblclick")[0]["id"] == "corner"
    assert events(b.page, "contextmenu")[0]["id"] == "corner"


def test_left_click_without_coordinate_uses_cursor(make_executor):
    ex, b = make_executor()
    ex.execute("mouse_move", {"coordinate": list(map(round, center(b.page, "#corner")))})
    ex.execute("left_click", {})
    assert [e["id"] for e in events(b.page, "click")] == ["corner"], \
        "a click with no coordinate happens wherever the mouse already is (browser.cursor)"


@pytest.mark.parametrize("inp", [
    {"coordinate": [5000, 10]},   # off the right edge of the screenshot
    {"coordinate": [-1, 10]},     # negative
    {"coordinate": [10]},         # not [x, y]
    {"coordinate": "10,10"},      # not a list
    {"coordinate": [True, 10]},   # bool is an int in Python, but it isn't a coordinate
])
def test_bad_coordinates_raise(make_executor, inp):
    ex, b = make_executor()
    with pytest.raises(ValueError):
        ex.execute("left_click", inp)
    assert events(b.page, "click") == [], "validate before touching the browser"
