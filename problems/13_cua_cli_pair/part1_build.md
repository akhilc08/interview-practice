# Part 1: Build the CLI

Implement the `starter/` package. Each level has its own test file; get it green
before moving on. Running `uv run pytest` tests `starter` by default.

Rough pacing: L1 10 min, L2 20, L3 15, L4 15. In the real interview you will
talk through this with a partner, so say your plan out loud before typing.

Allowed references: the computer-use doc, the
[Playwright Python docs](https://playwright.dev/python/docs/api/class-mouse), and
this folder's README cheat sheet. No AI.

---

## Level 1: `scaling.py` (`tests/test_1_scaling.py`)

- `visual_tokens(w, h)` is `ceil(w/28) * ceil(h/28)`.
- `get_scale_factor(w, h)` returns the largest `s <= 1.0` such that `(int(w*s), int(h*s))` has a long edge of at most 2576 and at most 4784 visual tokens. Don't shrink more than about 10% past what the limits require.
- `scaled_size(w, h)` returns `(int(w*s), int(h*s))`.
- `to_viewport(x, y, scale, dpr)` maps screenshot pixels to CSS pixels.

## Level 2: `browser.py` + `actions.py` (`tests/test_2_actions.py`)

`Browser` (Playwright boilerplate given) needs the input methods: `move`,
`click`, `mouse_down/up`, `drag`, `type_text`, `press`, `hold`, `scroll`, `wait`.
All of them take CSS pixels. Keep `browser.cursor` up to date.

`ComputerExecutor(browser)`:
- `image_size`: the `(w, h)` Claude sees. The device screenshot is `width*dpr x height*dpr`, scaled to fit the limits.
- `screenshot_block()`: a base64 **PNG** image block of exactly `image_size`.
- `execute(name, input)` runs one toolset member and returns `"OK"`, `"X=.., Y=.."` for `cursor_position`, or `[image_block]` for `screenshot` and `zoom`.
  - Coordinates come in as screenshot pixels and must be mapped to CSS before calling `Browser`.
  - Clicks with no `coordinate` act at the current cursor. `text` on clicks, drag and scroll holds modifiers (`"shift"`, `"ctrl+shift"`).
  - `scroll_amount` is in "clicks"; use 100 CSS px per click. Down is positive y.
  - `key` text comes in xdotool / Claude style (`"Return"`, `"ctrl+a"`, `"BackSpace"`, `"Page_Down"`) and must be translated to Playwright names (`to_playwright_keys`). Lookups are case-insensitive. Honor `repeat`.
  - `zoom` takes `region: [x0, y0, x1, y1]` in screenshot pixels and returns that crop, still within the limits.
  - Raise `ValueError` for unknown actions, a coordinate that isn't `[x, y]` or lies outside the screenshot, an unknown scroll direction, or a missing `text` for `type`.

## Level 3: `loop.py` (`tests/test_3_loop.py`)

`run_agent(client, task, executor, *, system, max_iterations, on_action)`:
- The first user message is `[text(task), executor.screenshot_block()]`.
- Each iteration calls `client.create(system=..., messages=..., tools=TOOLS)`, which returns a response **dict**.
- Append the assistant content **unchanged**.
- `stop_reason` of `refusal` or `max_tokens` ends the run with that status.
- No `tool_use` blocks means `"done"`, with `final_text` set to the joined text blocks.
- Otherwise call `process_tool_calls`, which runs the actions in order. On the first exception, that block gets `"Error: <msg>"` with `is_error`, and every later block gets `NOT_EXECUTED` with `is_error`. Every result echoes `toolset_name: "computer"`. All results go back in one user message.
- Stop after exactly `max_iterations` model calls, with status `"max_iterations"`.

`harness/fake_claude.py` rejects bad requests with messages that say what is
wrong. Read them.

## Level 4: `model.py` + `cli.py` (`tests/test_4_cli.py`)

`model.py`:
- `TOOLS` declares the toolset.
- `build_system_prompt(url, image_size)` must mention the screenshot size as `WxH`.
- `AnthropicModel.create` calls `anthropic.Anthropic().messages.create(model="claude-opus-5-5", ...)` and returns `response.model_dump(mode="json", exclude_none=True)`.

`cli.py`: `main(argv=None, client=None) -> int`

```
cua TASK --url URL [--max-steps N=25] [--width 1280] [--height 800] [--dpr 1.0]
         [--headed] [--model claude-opus-5-5] [--effort low|...|max] [--log-dir DIR]
```

- Validate input at the boundary, which exits with code 2 via argparse:
  - the URL scheme must be http, https or file;
  - a file URL must exist, and an http(s) URL must have a host;
  - `--max-steps`, `--width` and `--height` must be at least 1.
- Print each action as it runs, e.g. `[3] left_click {"coordinate": [512, 300]}`.
- On `done`, print the final text.
- Exit codes:
  - `0`: done
  - `2`: ran out of steps
  - `3`: refusal or max_tokens
  - `1`: an exception from the client or the browser, with the message on stderr
- `--log-dir` writes `transcript.json` (image data replaced by file names) and every image as a `.png`.

**Stretch (talk through it if time allows):**
- retries on 429 or 529;
- a `--confirm` flag that asks before typing into password fields;
- a domain allowlist (prompt injection);
- what happens to context after 50 screenshots.
