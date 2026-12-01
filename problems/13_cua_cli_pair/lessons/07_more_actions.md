# Lesson 7: Scroll, drag, and the rest

**You'll write:** the remaining `_do_` methods in `actions.py`.
**Test:** `uv run pytest tests/test_07_more_actions.py`
**Time:** about 20 minutes

Every one of these uses something you already have: `_point`,
`parse_modifiers`, `self.scale` and `self.dpr`.

## scroll

```python
{"scroll_direction": "down", "scroll_amount": 5, "coordinate": [640, 400], "text": "shift"}
```

- `scroll_amount` is in "clicks" of a mouse wheel. Use `SCROLL_PX` = 100 CSS px per click.
- Turn the direction into `(dx, dy)`. **Positive `dy` means down**, because
  screen y grows downward. Up is `(0, -1)`, down `(0, 1)`, left `(-1, 0)`,
  right `(1, 0)`. Getting the sign wrong makes the page scroll the opposite
  way, which is Part 2's bug 9.
- Scroll where `coordinate` is, or at `browser.cursor` if it's missing. The
  wheel scrolls whatever is under the mouse.
- Raise `ValueError` for any other direction.

Call `browser.scroll(x, y, dx * amount * SCROLL_PX, dy * amount * SCROLL_PX, modifiers=...)`.

## left_click_drag

```python
{"start_coordinate": [x0, y0], "coordinate": [x1, y1]}
```

Convert both points with `_point` and call `browser.drag(x0, y0, x1, y1, modifiers=...)`.

## left_mouse_down / left_mouse_up

These call `browser.mouse_down()` and `browser.mouse_up()`. Claude uses them
for drags that need a pause in the middle.

## cursor_position: the mapping in reverse

Claude asks "where is the mouse?" and expects the answer **in screenshot
pixels**, the same space it clicks in. `browser.cursor` is in CSS px, so
convert it the other way:

```
CSS px  ──(× dpr)──►  device px  ──(× scale)──►  screenshot px
```

Return `f"X={round(x)}, Y={round(y)}"`. If you return CSS px, the numbers are
wrong on Retina: about half what Claude expects. That's Part 2's bug 12.

## zoom

```python
{"region": [x0, y0, x1, y1]}   # screenshot px
```

Claude asks for a close-up of part of the screen. Convert both corners to CSS
px, then multiply by `dpr` to get device px. Crop a fresh device-resolution
screenshot to that box with `img.crop((left, top, right, bottom))`. If the crop
is over the limits, shrink it with `get_scale_factor`. Return `[image_block]`.

Pull the "PIL image → image block" code from lesson 4 into a helper so
`screenshot_block` and `zoom` can share it.

## wait

`browser.wait(inp["duration"])`, then return `"OK"`.

## Run it

```bash
uv run pytest tests/test_07_more_actions.py
uv run pytest            # everything so far
```

Next: [Lesson 8: watch it run end to end](08_end_to_end.md)
