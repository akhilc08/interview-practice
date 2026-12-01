"""Level 2: ComputerExecutor turns toolset actions into real browser input."""
import pytest

from conftest import center, decode_png, events, to_image


def test_screenshot_is_png_image_block(make_executor):
    ex, _ = make_executor()
    [block] = ex.execute("screenshot", {})
    assert decode_png(block).size == (1280, 800)
    assert isinstance(block["source"]["data"], str)


def test_retina_screenshot_fits_the_limits(make_executor):
    ex, _ = make_executor(dpr=2)
    [block] = ex.execute("screenshot", {})
    w, h = decode_png(block).size
    assert max(w, h) <= 2576
    assert ((w + 27) // 28) * ((h + 27) // 28) <= 4784


def test_screenshot_block_matches_execute(make_executor):
    ex, _ = make_executor()
    assert decode_png(ex.screenshot_block()).size == (1280, 800)


def test_left_click_hits_the_target(make_executor):
    ex, b = make_executor()
    [shot] = ex.execute("screenshot", {})
    size = decode_png(shot).size
    ex.execute("left_click", {"coordinate": to_image(center(b.page, "#corner"), size, 1280)})
    assert [e["id"] for e in events(b.page, "click")] == ["corner"]


@pytest.mark.parametrize("dpr", [1, 2])
def test_click_lands_on_far_corner_button_at_any_dpr(make_executor, dpr):
    ex, b = make_executor(width=1440, height=900, dpr=dpr)
    [shot] = ex.execute("screenshot", {})
    size = decode_png(shot).size
    ex.execute("left_click", {"coordinate": to_image(center(b.page, "#corner"), size, 1440)})
    assert [e["id"] for e in events(b.page, "click")] == ["corner"]


def test_click_with_modifier(make_executor):
    ex, b = make_executor()
    ex.execute("left_click", {"coordinate": list(map(round, center(b.page, "#corner"))), "text": "shift"})
    [click] = events(b.page, "click")
    assert click["shift"] is True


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
    assert [e["id"] for e in events(b.page, "click")] == ["corner"]


def test_type_text_with_spaces(make_executor):
    ex, b = make_executor()
    ex.execute("left_click", {"coordinate": list(map(round, center(b.page, "#username")))})
    ex.execute("type", {"text": "hello world"})
    assert b.page.input_value("#username") == "hello world"


def test_key_names_from_the_model_are_translated(make_executor):
    ex, b = make_executor()
    b.page.evaluate("""() => { document.getElementById('login').hidden = true;
                                document.getElementById('app').hidden = false; }""")
    ex.execute("left_click", {"coordinate": list(map(round, center(b.page, "#new-todo")))})
    ex.execute("type", {"text": "buy milk"})
    ex.execute("key", {"text": "Return"})
    assert b.page.locator("#todos li").all_inner_texts() == ["buy milk"]


def test_key_combo_holds_modifiers(make_executor):
    ex, b = make_executor()
    ex.execute("key", {"text": "ctrl+shift+k"})
    keydowns = events(b.page, "keydown")
    last = keydowns[-1]
    assert last["key"].lower() == "k" and last["ctrl"] and last["shift"]


def test_key_repeat(make_executor):
    ex, b = make_executor()
    ex.execute("left_click", {"coordinate": list(map(round, center(b.page, "#username")))})
    ex.execute("type", {"text": "abcd"})
    ex.execute("key", {"text": "BackSpace", "repeat": 3})
    assert b.page.input_value("#username") == "a"


def test_scroll_down_then_up(make_executor):
    ex, b = make_executor()
    ex.execute("scroll", {"coordinate": [640, 400], "scroll_direction": "down", "scroll_amount": 5})
    down = b.page.evaluate("window.scrollY")
    assert down >= 300
    ex.execute("scroll", {"coordinate": [640, 400], "scroll_direction": "up", "scroll_amount": 2})
    assert 0 < b.page.evaluate("window.scrollY") < down


def test_drag_moves_the_box(make_executor):
    ex, b = make_executor()
    start = list(map(round, center(b.page, "#drag")))
    ex.execute("left_click_drag", {"start_coordinate": start, "coordinate": [start[0] + 300, start[1]]})
    [drop] = events(b.page, "drop")
    assert drop["left"] == pytest.approx(400, abs=3)


def test_cursor_position_is_in_screenshot_pixels(make_executor):
    ex, _ = make_executor(width=1440, height=900, dpr=2)
    [shot] = ex.execute("screenshot", {})
    w, h = decode_png(shot).size
    ex.execute("mouse_move", {"coordinate": [w // 2, h // 2]})
    assert ex.execute("cursor_position", {}) == f"X={w // 2}, Y={h // 2}"


def test_zoom_returns_an_image(make_executor):
    ex, _ = make_executor()
    [block] = ex.execute("zoom", {"region": [0, 0, 400, 200]})
    assert decode_png(block).size == (400, 200)


def test_wait(make_executor):
    ex, _ = make_executor()
    assert ex.execute("wait", {"duration": 0.1}) is not None


@pytest.mark.parametrize("name,inp", [
    ("left_click", {"coordinate": [5000, 10]}),
    ("left_click", {"coordinate": [10]}),
    ("left_click", {"coordinate": [-1, 10]}),
    ("scroll", {"coordinate": [10, 10], "scroll_direction": "sideways", "scroll_amount": 1}),
    ("type", {}),
    ("teleport", {}),
])
def test_bad_input_raises(make_executor, name, inp):
    ex, _ = make_executor()
    with pytest.raises(ValueError):
        ex.execute(name, inp)
