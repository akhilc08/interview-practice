# Lesson 5: Clicking (the "act" step, and coordinate mapping)

**You'll write:** `to_viewport` in `scaling.py`, plus `parse_modifiers`, `_point`, `_click` and `_do_mouse_move` in `actions.py`.
**Test:** `uv run pytest tests/test_05_clicking.py`
**Time:** about 25 minutes

This is the lesson to know cold. Coordinate mapping is the most common bug in
computer-use code, and the easiest one for an interviewer to plant.

## Concepts

### Three kinds of pixels

| Space | Who uses it | Example: 1280x800 window, DPR 2 |
|---|---|---|
| **Screenshot px** | Claude: every coordinate it sends | 2418x1511 (shrunk to fit the limits) |
| **Device px** | the raw screenshot from the browser | 2560x1600 |
| **CSS px** | web pages, and Playwright's `page.mouse` | 1280x800 |

The screenshot goes CSS → device → screenshot. A click has to go back the
other way:

```
screenshot px  ──(÷ scale)──►  device px  ──(÷ dpr)──►  CSS px
```

```python
def to_viewport(x, y, scale, dpr):
    return x / scale / dpr, y / scale / dpr
```

**Worked example:** Claude wants the center of the page. In its 2418x1511
screenshot that's (1209, 755.5).
- ÷ scale: 1209 / 0.9449 = 1279.5, so device px ≈ (1279.5, 799.5).
- ÷ dpr: 1279.5 / 2 = 639.7, so CSS px ≈ **(639.7, 399.8)**, the center of 1280x800. ✓

### What goes wrong when you get it wrong

| Mistake | Effect at DPR 2, scale 0.945 |
|---|---|
| Forget `÷ dpr` | Clicks land at twice the right position: down and to the right, and off the page beyond the middle |
| `× scale` instead of `÷ scale` | Clicks land about 11% short: up and to the left, worse toward the bottom right (Part 2's bug 3) |
| Forget it entirely | Only correct at DPR 1 with no scaling, so it works on your Linux box and fails on a MacBook |

The pattern is worth noticing. If the miss **grows with distance from the
top-left corner**, a multiplier is wrong. If it's the same everywhere, an
offset is wrong.

### Check before you act

Claude can send a bad coordinate: off the screenshot, negative, `[x]` with no
y, or a string. Raise `ValueError` with a clear message **before** touching
the browser. Lesson 3's loop turns it into an error result, and Claude
corrects itself on the next try.

One Python trap: `isinstance(True, int)` is `True`, so check for `bool` explicitly.

```python
def _point(self, coord):
    if not isinstance(coord, (list, tuple)) or len(coord) != 2:
        raise ValueError(f"coordinate must be [x, y], got {coord!r}")
    # each of x and y: a number (not bool), 0 <= v <= image_size - 1
    ...
    return to_viewport(x, y, self.scale, self.dpr)
```

### The five clicks share one method

`CLICKS` maps each action to `(button, click_count)`. For example,
`double_click` is `("left", 2)`. `_click(name, inp)`:
1. **Where:** `self._point(inp["coordinate"])` if a coordinate was given.
   Otherwise `self.browser.cursor`, since a click with no coordinate happens
   wherever the mouse already is.
2. **Modifiers:** `inp.get("text")` names keys to hold during the click, such
   as `"shift"` or `"ctrl+shift"`. `parse_modifiers` turns that into
   Playwright names using `MODIFIERS`, e.g. `["Control", "Shift"]`.
3. Call `self.browser.click(x, y, button=..., clicks=..., modifiers=...)` and return `"OK"`.

`_do_mouse_move` converts the coordinate and calls `self.browser.move(x, y)`.
The browser updates `browser.cursor` itself.

## Your task

1. `to_viewport` in `scaling.py`.
2. `parse_modifiers(text)`: `None` or `""` gives `[]`. Otherwise split on `"+"`,
   look up each lowercase part in `MODIFIERS`, and raise `ValueError` for an unknown one.
3. `_point`, `_click` and `_do_mouse_move`.

## Run it

```bash
uv run pytest tests/test_05_clicking.py
```

A failing DPR test prints where the target was and where the click actually
landed, in CSS px. Work out the ratio between the two and you'll know which
operation is wrong.

## Check yourself

<details><summary>DPR 2, scale 0.9449. Claude says (500, 300). Where does Playwright click?</summary>

500 / 0.9449 / 2 ≈ 264.6 and 300 / 0.9449 / 2 ≈ 158.7, so CSS (264.6, 158.7).
</details>

<details><summary>Your agent works on your Linux laptop but misses every click on a teammate's MacBook. First guess?</summary>

DPR. Your laptop is DPR 1, so a missing `÷ dpr` makes no difference there.
The MacBook is DPR 2, so every click lands at twice the right coordinates.
</details>

Next: [Lesson 6: the keyboard](06_keyboard.md)
