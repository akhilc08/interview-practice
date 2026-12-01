"""Lesson 6: typing and keys."""
import pytest

from conftest import center, events


@pytest.mark.parametrize("claude,playwright", [
    ("Return", "Enter"),
    ("return", "Enter"),
    ("BackSpace", "Backspace"),
    ("Page_Down", "PageDown"),
    ("Escape", "Escape"),
    ("ctrl+a", "Control+a"),
    ("ctrl+shift+k", "Control+Shift+k"),
    ("cmd+Return", "Meta+Enter"),
    ("a", "a"),
    ("F5", "F5"),
])
def test_to_playwright_keys(impl, claude, playwright):
    assert impl.actions.to_playwright_keys(claude) == playwright


def test_type_text_with_spaces(make_executor):
    ex, b = make_executor()
    ex.execute("left_click", {"coordinate": list(map(round, center(b.page, "#username")))})
    ex.execute("type", {"text": "hello world"})
    assert b.page.input_value("#username") == "hello world"


def test_return_key_adds_a_todo(make_executor):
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
    last = events(b.page, "keydown")[-1]
    assert last["key"].lower() == "k" and last["ctrl"] and last["shift"]


def test_key_repeat(make_executor):
    ex, b = make_executor()
    ex.execute("left_click", {"coordinate": list(map(round, center(b.page, "#username")))})
    ex.execute("type", {"text": "abcd"})
    ex.execute("key", {"text": "BackSpace", "repeat": 3})
    assert b.page.input_value("#username") == "a"


def test_type_without_text_raises(make_executor):
    ex, _ = make_executor()
    with pytest.raises(ValueError):
        ex.execute("type", {})
