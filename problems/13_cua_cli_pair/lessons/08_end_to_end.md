# Lesson 8: Watch it run, then break it on purpose

**You'll write:** nothing new.
**Test:** `uv run pytest tests/test_08_end_to_end.py`
**Time:** about 20 minutes. Don't skip this one: it's the best preparation for Part 2.

## Watch your agent

```bash
uv run python -m harness.watch            # a visible Chrome window
uv run python -m harness.watch --dpr 2    # the same thing as a Retina screen
```

FakeClaude plays a script: sign in as alice, then add "buy milk". The viewer
prints every step of the loop:

```
viewport 1280x800 CSS px, dpr 2.0 -> device screenshot 2560x1600 -> Claude sees 2418x1511 (scale 0.945)

== model call 1 ==================================================
OBSERVE  sending 1 message(s). The newest one (user):
           - text "Sign in as alice (password hunter2) and add a todo 'buy milk'"
           - image 2418x1511
PREDICT  Claude replied (stop_reason=tool_use):
           - thinking (signature sig_0)
           - text "I'll take 2 action(s)."
           - tool_use toolu_00_0: left_click {"coordinate": [359, 235]}
           - tool_use toolu_00_1: type {"text": "alice"}
           browser.click(190.0, 124.3, button='left', clicks=1)       <- after your mapping, in CSS px
ACT      ran left_click: tool_result toolu_00_0: OK
```

A **red ring** on the page marks where each click actually landed.

Follow one action all the way through. Claude chose (359, 235) in a 2418x1511
image. Your code divided by 0.945 and by 2 and got CSS (190.0, 124.3). Playwright
clicked there, and the ring appeared on the username box.

## Break it on purpose

Make each change, run the viewer and the tests, look at the symptom, then undo
it. The goal is to connect each symptom to its cause, because Part 2 hands you
only symptoms.

| # | Break this | Run | What you should see |
|---|---|---|---|
| 1 | In `to_viewport`, delete `/ dpr` | `watch --dpr 2` | The ring lands far down and to the right; sign-in never happens |
| 2 | In `run_agent`, append `[b for b in content if b["type"] != "thinking"]` instead of `content` | `watch` | A 400 on call 2: "assistant turn 0 differs..." |
| 3 | In `process_tool_calls`, remove `toolset_name` | `watch` | A 400 on call 2: "must echo toolset_name" |
| 4 | In `screenshot_block`, skip the resize | `watch --dpr 2` | A 400 on call 1: "image is 2560x1600 (5336 visual tokens)" |
| 5 | In `to_playwright_keys`, look up `part` instead of `part.lower()` | `watch` | The `key Return` action errors with "Unknown key", and the todo isn't added |
| 6 | In the loop, treat "has a text block" as done | `watch` | It stops after one call, since FakeClaude narrates every turn |

For each one, also say out loud **which step of the loop** broke: observe,
predict or act. In the interview, saying that before you touch the code shows
you understand the system.

## Run the test

```bash
uv run pytest tests/test_08_end_to_end.py
```

It runs the same script at 1440x900 and DPR 2.

Next: [Lesson 9: the CLI and the real API](09_cli.md)
