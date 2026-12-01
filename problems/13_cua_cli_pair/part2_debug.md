# Part 2: Debug the CLI

Teammates shipped two versions of the `cua` CLI, and users are unhappy with
both. Each version has its own set of bug reports below. The tests in `tests/`
describe the correct behavior.

| Round | Code | Bugs | Time | What it's for |
|---|---|---|---|---|
| 1 | `buggy/` | 12 | 25 min | **Drill.** The classic bugs. The lessons cover every one, so this checks you can go from symptom to cause quickly. |
| 2 | `buggy2/` | 8 | 40 min | **Mock interview.** Bugs the lessons never show: the same symptom as a Round 1 bug with a different cause, bugs hidden behind other bugs, and plausible-looking "improvements". Do it cold. |

**Allowed:** the computer use docs and `lessons/reference.md`. No AI.

```bash
uv run pytest --impl buggy -x                                 # stop at the first failure
uv run pytest --impl buggy2 tests/test_05_clicking.py         # one area at a time
uv run python -m harness.watch --impl buggy2                  # watch it run (and fail)
uv run python -m harness.watch --impl buggy2 --dpr 2          # ...on a Retina-sized screen
uv run python -m buggy2 --url "file://$PWD/harness/site/index.html" "task"   # the real CLI (needs an API key)
```

## Rules

- **Make small, targeted fixes**, and put a one-line `# BUG:` comment above each one.
- **Only change a line if you can say which input makes it misbehave.**
- **Expect fixes to uncover more bugs.** Some bugs hide behind others, so a test
  can move from one failure message to another as you go.

## The habit to practice (this is what the interviewer is watching)

1. **Restate the symptom as a step of the loop.** Is it observe (the
   screenshot), predict (the request or the history), or act (turning an
   action into browser input)? Say it out loud.
2. **Find evidence before you edit:** a failing assertion, a FakeClaude 400,
   the viewer's `browser.click(...)` line, or a `print`.
3. **Fix one thing, then rerun.** Don't fix three things at once.

---

## Round 1: `buggy/` (12 bugs)

1. "Every run stops after one step and prints something like *I'll click the Sign in button*."
2. "On my MacBook (Retina) the API rejects the very first request because the image is too large."
3. "After I worked around that, clicks on Retina land up and to the left of the target, and it gets worse toward the bottom right."
4. "The API says the screenshot's media type doesn't match its bytes."
5. "On the second request the API says the `tool_result` blocks are malformed."
6. "When one action in a batch fails, the next request is rejected because some `tool_use` ids have no result."
7. "The second request is rejected with *assistant turn differs from the response the API returned*."
8. "`--max-steps 3` made 4 API calls and the bill was higher than expected."
9. "Claude asked to scroll down and the page didn't move."
10. "The agent can't type 'buy milk'. Single letters work."
11. "Pressing `Return` crashes with *Unknown key*."
12. "Claude asks for `cursor_position` on Retina and gets numbers that don't match the screenshot."

<details>
<summary>Round 1 hints (open one at a time)</summary>

- Bugs 1, 7 and 8 are in `run_agent` (lessons 1 and 2).
- Bugs 5 and 6 are in `process_tool_calls` (lessons 2 and 3).
- Bugs 2, 3 and 12 are about the three kinds of pixel: CSS, device (CSS × DPR) and screenshot (device × scale). See lessons 4, 5 and 7.
- Bug 4: what do a PNG's first bytes look like? (lesson 4)
- Bug 9: which way is positive y on a screen? (lesson 7)
- Bug 10: Playwright has two keyboard methods, and only one of them takes arbitrary text. (lesson 6, and `browser.py`)
- Bug 11: which case are the `KEY_ALIASES` keys in? (lesson 6)
</details>

---

## Round 2: `buggy2/` (8 bugs)

1. "The second request is always rejected with *roles must alternate between 'user' and 'assistant'*."
2. "Any run where Claude clicks something dies on the next request with *assistant turn differs from the response the API returned*. We checked: we do send the thinking blocks back."
3. "When Claude's reply gets cut off, `cua` prints half a sentence and exits 0, as if the task had finished."
4. "On my MacBook every click lands at about half its intended position, up and to the left. On an external monitor it works."
5. "After we fixed the MacBook clicks, Claude can't click anything near the right or bottom of the page. The tool result says *coordinate[0] must be a number in [0, 1279]*."
6. "After Claude shift-clicks something once, every later click is also a shift-click. Links start opening in new windows."
7. "Our wrapper script reads stderr to detect failures, but when the API is overloaded, `cua` writes nothing to stderr."
8. "On Retina, the system prompt tells Claude *Screenshots are 1280x800 pixels*, but `--log-dir` shows the screenshots we send are 2418x1511."

<details>
<summary>Round 2 hints (open one at a time)</summary>

- Bug 1: someone added something "helpful" to the loop. What are the rules for message roles, and where do tool results have to go?
- Bug 2: the thinking blocks are fine. What else could make a turn differ from what the API sent? Think about which objects the history and the executor share.
- Bug 3: list every `stop_reason` and say what the loop does with each one.
- Bugs 4, 5 and 8 all live in the code that decides screenshot size and coordinate limits. Write down the three sizes (CSS, device, image) for 1280x800 at DPR 2, then check every place that uses one of them.
- Bug 6: modifiers are pressed, then released. Look at what `parse_modifiers` returns, and how many times that value gets iterated.
- Bug 7: `print` goes to stdout unless you tell it otherwise.
</details>

<details>
<summary>Round 2 answers (only after you've finished, or the 40 minutes are up)</summary>

1. `loop.py`: after the tool results, a fresh screenshot is appended as a **second** user message. Two user messages in a row break role alternation. Remove it. If you want the screenshot, put it in the same user message, *after* the `tool_result` blocks.
2. `actions.py` `_click`: `inp.pop("coordinate")` changes the input dict. That dict is the same object stored in the assistant message in `messages`, so the history gets edited. Use `inp.get`. Lesson: never change data you were handed and don't own.
3. `loop.py`: only `"refusal"` is checked, so a cut-off reply falls through to "no tool_use, so done". Handle `"max_tokens"` too.
4. `actions.py` `__init__`: the device size is computed without `* dpr`. The image is resized to the CSS size, but `to_viewport` still divides by `dpr`, so clicks land at half their position.
5. `actions.py` `_point`: the bounds are checked against `browser.width` and `browser.height` (CSS px) instead of `image_size`. Bug 4 hid it, because both sizes were equal until bug 4 was fixed.
6. `actions.py` `parse_modifiers` returns a generator. `_held` iterates it once to press the keys. When it iterates again to release them, the generator is already empty, so nothing is released. Return a list.
7. `cli.py`: `print(f"error: {err}")` needs `file=sys.stderr`.
8. `cli.py`: the system prompt is built from `(args.width, args.height)` instead of `executor.image_size`. Bug 4 hid it too. On the real API this makes Claude reason about the wrong coordinate space.
</details>

## Debrief questions (answer out loud)

- Why does the doc say to stop at the first failure in a batch instead of running the rest?
- Why must thinking blocks be sent back unchanged, even when their text is empty?
- Round 1 bug 7 and Round 2 bug 2 give the same error. How would you tell them apart in under a minute?
- Round 1 bug 3 and Round 2 bug 4 both make Retina clicks land up and to the left. What single number, printed once, tells you which one you have?
- Name two ways a malicious page could hijack this agent, and one mitigation for each.
