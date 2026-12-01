"""Lesson 7: scroll, drag, cursor_position, zoom, wait."""
import pytest

from conftest import center, decode_png, events


def test_scroll_down_then_up(make_executor):
    ex, b = make_executor()
    ex.execute("scroll", {"coordinate": [640, 400], "scroll_direction": "down", "scroll_amount": 5})
    down = b.page.evaluate("window.scrollY")
    assert down >= 300, f"scrolled down 5 clicks but window.scrollY is {down}"
    ex.execute("scroll", {"coordinate": [640, 400], "scroll_direction": "up", "scroll_amount": 2})
    after = b.page.evaluate("window.scrollY")
    assert 0 < after < down, f"scrolling up should reduce scrollY (was {down}, now {after})"


def test_scroll_without_coordinate_uses_cursor(make_executor):
    ex, b = make_executor()
    ex.execute("mouse_move", {"coordinate": [640, 400]})
    ex.execute("scroll", {"scroll_direction": "down", "scroll_amount": 3})
    assert b.page.evaluate("window.scrollY") >= 200


def test_bad_scroll_direction_raises(make_executor):
    ex, _ = make_executor()
    with pytest.raises(ValueError):
        ex.execute("scroll", {"coordinate": [10, 10], "scroll_direction": "sideways", "scroll_amount": 1})


def test_drag_moves_the_box(make_executor):
    ex, b = make_executor()
    start = list(map(round, center(b.page, "#drag")))
    ex.execute("left_click_drag", {"start_coordinate": start, "coordinate": [start[0] + 300, start[1]]})
    [drop] = events(b.page, "drop")
    assert drop["left"] == pytest.approx(400, abs=3), "the box starts at left=100 and should move 300px right"


def test_cursor_position_is_in_screenshot_pixels(make_executor):
    ex, _ = make_executor(width=1440, height=900, dpr=2)
    w, h = decode_png(ex.screenshot_block()).size
    ex.execute("mouse_move", {"coordinate": [w // 2, h // 2]})
    got = ex.execute("cursor_position", {})
    assert got == f"X={w // 2}, Y={h // 2}", \
        f"moved to ({w // 2}, {h // 2}) in screenshot pixels, so that's what cursor_position should report; got {got!r}"


def test_zoom_returns_an_image_of_the_region(make_executor):
    ex, _ = make_executor()
    out = ex.execute("zoom", {"region": [0, 0, 400, 200]})
    assert isinstance(out, list) and decode_png(out[0]).size == (400, 200)


def test_wait(make_executor):
    ex, _ = make_executor()
    assert ex.execute("wait", {"duration": 0.1}) == "OK"
