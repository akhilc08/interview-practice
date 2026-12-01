# Lesson 4: Screenshots (the "observe" step)

**You'll write:** `scaling.py`, plus `ComputerExecutor.__init__`, `screenshot_block` and `_do_screenshot` in `actions.py`.
**Test:** `uv run pytest tests/test_04_screenshots.py`
**Time:** about 25 minutes. If you already wrote `scaling.py`, the first half of the tests should pass already.

## Concepts

### An image block

The API takes images as JSON:

```python
{"type": "image",
 "source": {"type": "base64", "media_type": "image/png", "data": "iVBORw0KGgo..."}}
```

- **base64:** JSON can't hold raw bytes, so you encode the PNG bytes as text:
  `base64.b64encode(png_bytes).decode("ascii")`. `b64encode` returns `bytes`,
  and `.decode` turns that into the `str` JSON needs.
- **`media_type` must match the bytes.** The API looks at the first bytes of
  the file. A PNG always starts with `\x89PNG`. Labelling PNG bytes as
  `image/jpeg` is a 400, which is Part 2's bug 4.

### The API rejects screenshots that are too big

For the toolset models, an image is rejected if:
- its long edge is over **2576 px**, or
- it costs over **4784 visual tokens**.

The API cuts an image into 28x28 tiles and charges one visual token per tile.
A partly filled tile still counts, so
`visual_tokens(w, h) = ceil(w/28) * ceil(h/28)`. For example,
1280x800 is 46 x 29 = 1334 tokens.

**The API does not shrink images for you.** If yours is too big, the request
fails. So you shrink it before sending.

### Why screenshots can be bigger than the browser window

A browser window is measured in **CSS pixels**, the units web pages use. A
1280x800 window is 1280x800 CSS px.

On a Retina screen, each CSS pixel is drawn with a 2x2 block of physical
pixels. The ratio is the **device pixel ratio (DPR)**, and it's 2 on a
Retina Mac. Screenshots record the physical pixels, so:

```
1280x800 window, DPR 1  ->  1280x800 screenshot       1334 tokens: fits
1280x800 window, DPR 2  ->  2560x1600 screenshot      92 x 58 = 5336 tokens: too big
```

Nothing is stretched: a Retina screen really has more pixels. The browser in
this project takes the DPR as `device_scale_factor` and keeps it in `browser.dpr`.

### Choosing the scale factor

`get_scale_factor(w, h)` returns how much to shrink a `w x h` image:

- If the image already fits, return `1.0`. Never make it bigger.
- Otherwise, shrink just enough to fit. Smaller images are blurrier, and Claude
  clicks less accurately on blurry images. The tests require you to use at
  least 90% of the token budget, so "halve until it fits" fails.

How to compute it:
1. **Long-edge limit:** `s <= 2576 / max(w, h)`.
2. **Token limit:** tokens are roughly `w*h / 784`, where 784 is 28 x 28.
   Shrinking both sides by `s` shrinks the area by `s²`. So
   `s <= sqrt(4784 * 784 / (w * h))`.
3. Take the smallest of `1.0` and those two values.
4. The `ceil` rounding can still leave you a token or two over. Check with
   `visual_tokens(int(w*s), int(h*s))`, and while it's over, take `s -= 0.001`.

For 2560x1600 this gives `s ≈ 0.945`, so the image is 2418x1511 at 4698
tokens. That's 98% of the budget.

`scaled_size(w, h)` is `(int(w*s), int(h*s))`.

### What the executor works out once, at startup

```python
device_w = round(browser.width * browser.dpr)    # the screenshot's real size
device_h = round(browser.height * browser.dpr)
self.scale = get_scale_factor(device_w, device_h)
self.image_size = (int(device_w * self.scale), int(device_h * self.scale))   # what Claude sees
```

Every screenshot is resized to `image_size`. Lesson 5 uses `self.scale` and
`self.dpr` to map Claude's coordinates back.

### Pillow cheat sheet

```python
img = Image.open(io.BytesIO(png_bytes))             # bytes -> image
img = img.resize((w, h), Image.LANCZOS)             # resize (LANCZOS keeps it sharp)
buf = io.BytesIO(); img.save(buf, format="PNG")     # image -> PNG bytes
png_bytes = buf.getvalue()
```

`browser.screenshot()` returns PNG bytes at device resolution.

## Your task

1. Finish `scaling.py`: `visual_tokens`, `get_scale_factor`, `scaled_size`.
   Leave `to_viewport` for now if you haven't written it; it's lesson 5.
2. In `ComputerExecutor.__init__`, set `self.scale` and `self.image_size`.
3. `screenshot_block()`: take a screenshot, resize it to `image_size` if it
   isn't that size already, and return the image block.
4. `_do_screenshot(inp)`: return `[self.screenshot_block()]`. It's a list,
   because a tool_result's content is a list of blocks.

## Run it

```bash
uv run pytest tests/test_04_screenshots.py
```

## Check yourself

<details><summary>A 1920x1080 window at DPR 2: what does Claude see?</summary>

The device screenshot is 3840x2160. The long edge gives s ≤ 2576/3840 ≈ 0.6708.
Tokens give s ≤ sqrt(4784·784 / (3840·2160)) ≈ 0.6725. The long edge is the
tighter limit, so s ≈ 0.6708 and the image is 2576x1449, which is exactly 4784
tokens. Claude sees only about two-thirds of the device pixels in each
direction. The docs advise against screens above 1920x1080 for this reason.
</details>

<details><summary>What does a Retina user see if you forget to resize?</summary>

A 2560x1600 image at 5336 tokens, and the very first request is rejected.
That's Part 2's bug 2.
</details>

Next: [Lesson 5: clicking](05_clicking.md)
