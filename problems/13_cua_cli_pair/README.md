# Computer-use agent CLI: pair-programming practice

Practice for a 45-minute pair-programming round: "build a simple CLI tool that
runs a computer-use agent on a website, then debug it." It is built on the
[Claude computer use tool docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool).

| Part | What you do | Time |
|---|---|---|
| [Part 1: build](part1_build.md) | Implement `starter/` until the tests pass: scaling, browser actions, agent loop, CLI | 4 levels, ~60 min total |
| [Part 2: debug](part2_debug.md) | `buggy/` is a complete CLI with 12 planted bugs. Find them from symptoms. | 40 min |

For a full mock, do Part 2 first, cold, against a timer. It is the closest
match to "the interview heavily requires the doc for the debugging exercise".

## Setup

```bash
cd problems/13_cua_cli_pair
uv sync
uv run playwright install chromium      # one-time, ~100 MB

uv run pytest tests/test_1_scaling.py             # Part 1, one level at a time (defaults to --impl starter)
uv run pytest --impl buggy -x                     # Part 2
```

Everything runs offline. `harness/fake_claude.py` stands in for the API. It
scripts Claude's turns and rejects requests that break the API's rules with
400-style errors, so a wrong `tool_result` fails the way the real API would.
`harness/site/index.html` is the target website: a login form, a todo list, a
corner button, a draggable box and a tall page for scrolling.

To run against the real API once your CLI works, sign in first (`ant auth login`,
or set `ANTHROPIC_API_KEY`):

```bash
uv run python -m starter --url "file://$PWD/harness/site/index.html" --headed \
  --log-dir runs/1 "Sign in as alice with password hunter2, then add a todo 'buy milk'"
```

---

## Cheat sheet: how a CUA agent works (from the doc)

### The loop: observe, predict, act

1. **Observe.** Capture a screenshot of the browser and send it as a base64 image block. The first user turn is the task text **followed by** the screenshot. The doc says instruction text before the image improves click accuracy.
2. **Predict.** Call the Messages API with the computer toolset declared. Claude replies with zero or more `tool_use` blocks, one per action, each carrying `"toolset_name": "computer"`.
3. **Act.** Execute each action in order in the browser, mapping Claude's screenshot coordinates back to page coordinates. Send one `tool_result` per `tool_use`, all in **one** user message.
4. Repeat until Claude answers with **no** tool calls, which means done, or a `max_iterations` cap is reached.

```python
for _ in range(max_iterations):
    response = client.messages.create(model=..., max_tokens=..., messages=messages, tools=TOOLS)
    messages.append({"role": "assistant", "content": response.content})   # ALL of it, unchanged
    tool_results = process_tool_calls(response)
    if not tool_results:
        return messages                       # no tool use: task complete
    messages.append({"role": "user", "content": tool_results})
```

### Tool versions

| Type | Models | Beta header |
|---|---|---|
| `computer_toolset_20260801` | Opus 5.5 / 5, Sonnet 5.5 / 5, Haiku 5.5, Fable / Mythos 5.x | none |
| `computer_20251124` | Opus 4.5 to 4.8, Sonnet 4.6, Fable / Mythos 5.1 / 5 (and the 5.5 models on Bedrock only) | `computer-use-2025-11-24` |
| `computer_20250124` | Sonnet 4.5, Haiku 4.5, Opus 4.1, Sonnet 4, Opus 4 | `computer-use-2025-01-24` |

On the Claude API, Opus 5.5 and Sonnet 5.5 return a 400 for `computer_20251124`.

**Toolset (new):** declared as `{"type": "computer_toolset_20260801"}`, with optional
`configs` such as `{"zoom": {"enabled": false}}`. It **rejects** `name`,
`display_width_px`, `display_height_px`, `display_number` and `enable_zoom`.
Each action is its own tool name (`left_click`, `screenshot`, ...), and the
input has no `action` field.

**Earlier versions (be ready if the interviewer's starter code uses these):**
there is one tool, `{"type": "computer_20250124", "name": "computer", "display_width_px": 1024, "display_height_px": 768}`,
and each call is `{"name": "computer", "input": {"action": "left_click", "coordinate": [x, y]}}`.
They need the beta header (`client.beta.messages.create(..., betas=["computer-use-2025-01-24"])`).
`tool_result` blocks for them have no `toolset_name`.

### Toolset members (17)

| Member | Input |
|---|---|
| `screenshot` | `{}`, which returns an image |
| `zoom` | `region: [x0, y0, x1, y1]`, which returns an image of that region |
| `left_click`, `right_click`, `middle_click`, `double_click`, `triple_click` | `coordinate?: [x, y]` (none means click at the cursor), `text?` modifiers (`"shift"`, `"ctrl+shift"`) |
| `left_click_drag` | `start_coordinate`, `coordinate`, `text?` |
| `mouse_move` | `coordinate` |
| `left_mouse_down`, `left_mouse_up` | `{}` |
| `cursor_position` | `{}`, which returns text such as `X=512, Y=384` |
| `scroll` | `scroll_direction` (up/down/left/right), `scroll_amount`, `coordinate?`, `text?` |
| `type` | `text` |
| `key` | `text` (`"ctrl+s"`, `"Return"`), `repeat?` (1 to 100) |
| `hold_key` | `text`, `duration` (seconds, up to 300) |
| `wait` | `duration` (seconds, up to 300) |

### Result shapes

```json
{"type": "tool_result", "tool_use_id": "toolu_...", "toolset_name": "computer",
 "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "iVBOR..."}}]}

{"type": "tool_result", "tool_use_id": "toolu_...", "toolset_name": "computer", "content": [{"type": "text", "text": "OK"}]}

{"type": "tool_result", "tool_use_id": "toolu_...", "toolset_name": "computer", "content": "Error: ...", "is_error": true}
```

- **Batches:** run actions in order and **stop at the first failure**. Every later block still gets a result: `is_error: true`, `"Not executed: an earlier computer action in this turn failed."`. An unanswered `tool_use` is a 400.
- **Every result must echo `toolset_name`.** Only `screenshot` and `zoom` return images.
- `stop_reason`: `tool_use` (run tools), `end_turn` (done), `refusal` (check it before reading content), `max_tokens`.

### Screenshots and coordinates (the usual source of bugs)

- Coordinates are in **screenshot pixels**, with the origin at the top left.
- The limits for toolset models are **2576 px long edge** and **4784 visual tokens**, where visual tokens = `ceil(w/28) * ceil(h/28)`. The toolset **does not downscale**; it rejects oversized images. Older models allow 1568 px and about 1.15 MP.
- Scale down before sending, then scale back before clicking: `screen_x = x / scale`.
- **Retina, DPR 2:** a Playwright screenshot of a 1280x800 viewport is 2560x1600 pixels, but `page.mouse.click` takes CSS pixels. So `css_x = x / scale / dpr`.
- Recommended sizes are 1024x768 or 1280x720 for desktops, and 1280x800 or 1366x768 for web apps. Avoid anything above 1920x1080.

### Doc tips worth quoting in the interview

- Ask Claude to verify: *"After each step, take a screenshot and carefully evaluate if you have achieved the right outcome..."* and *"End each group of actions with a screenshot."*
- Prefer keyboard shortcuts for dropdowns and scrollbars.
- Cap iterations to bound cost. Each screenshot is about 1,000 to 1,800 input tokens, and the toolset definition adds about 4,500 tokens per request.
- **Pass response content back unchanged**, including thinking blocks. On Opus 5.5 and other 5.x models, editing or pruning history (including removing old screenshots) invalidates later thinking blocks.
- Security: webpages can carry prompt injection. Use an isolated browser profile, a domain allowlist, no real credentials, and human confirmation for consequential actions.
- Playwright gotchas: `mouse.wheel` doesn't wait for the scroll to finish; `keyboard.press` takes one key or combo (`"Control+a"`) while `keyboard.type` takes text; key names are `Enter`, `Backspace`, `PageDown`, `ArrowLeft` (not the xdotool names `Return`, `BackSpace`, `Page_Down`).
