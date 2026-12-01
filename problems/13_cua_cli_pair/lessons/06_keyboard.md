# Lesson 6: The keyboard

**You'll write:** `to_playwright_keys`, `_do_type`, `_do_key` and `_do_hold_key` in `actions.py`.
**Test:** `uv run pytest tests/test_06_keyboard.py`
**Time:** about 15 minutes

## Concepts

### Two keyboard actions

| Claude action | Means | Example input | Browser method |
|---|---|---|---|
| `type` | type this text, character by character | `{"text": "buy milk"}` | `browser.type_text(text)`, which uses Playwright's `keyboard.type` |
| `key` | press one key, or one combo | `{"text": "ctrl+a"}`, `{"text": "Return", "repeat": 3}` | `browser.press(keys, repeat)`, which uses Playwright's `keyboard.press` |

Playwright's two methods aren't interchangeable. `keyboard.press("buy milk")`
crashes with "Unknown key", because no key is called "buy milk". That's Part
2's bug 10.

### Key names: Claude and Playwright disagree

Claude uses xdotool names, from Linux. Playwright uses web key names:

| Claude says | Playwright wants |
|---|---|
| `Return` | `Enter` |
| `BackSpace` | `Backspace` |
| `Page_Down` | `PageDown` |
| `ctrl` | `Control` |
| `cmd` / `super` | `Meta` |
| `Up` | `ArrowUp` |

`KEY_ALIASES` in `actions.py` already has the table. **Its keys are lowercase**,
so lower-case each name before looking it up. Otherwise `"Return"` isn't found
and you get Part 2's bug 11.

A combo is several names joined with `+`. Translate each part, then join with `+` again:

```
"ctrl+shift+k"  ->  ["ctrl", "shift", "k"]  ->  ["Control", "Shift", "k"]  ->  "Control+Shift+k"
```

Leave names that aren't in the table alone: `"a"` stays `"a"`, and `"F5"` stays `"F5"`.

### hold_key

`{"text": "shift", "duration": 2}` means hold Shift for 2 seconds. Translate
the combo, split it into a list of keys, and call `browser.hold(keys, duration)`.

## Your task

1. **`to_playwright_keys(combo)`:** split on `"+"`, map each part through
   `KEY_ALIASES` using its lowercase form, and join. Raise `ValueError` for an
   empty combo.
2. **`_do_type`:** check that `inp["text"]` is a string (raise `ValueError` if
   it's missing), then call `browser.type_text`.
3. **`_do_key`:** read `repeat`, default 1, and call
   `browser.press(to_playwright_keys(text), repeat=repeat)`.
4. **`_do_hold_key`**, as described above.

All of them return `"OK"`.

## Run it

```bash
uv run pytest tests/test_06_keyboard.py
```

The `to_playwright_keys` tests don't need a browser, so get those passing first.

## Check yourself

<details><summary>Claude sends key "cmd+Return" to submit a form. What does Playwright receive?</summary>

`"Meta+Enter"`.
</details>

Next: [Lesson 7: scroll, drag and the rest](07_more_actions.md)
