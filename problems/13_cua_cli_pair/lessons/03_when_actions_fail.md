# Lesson 3: When an action fails

**You'll write:** error handling in `process_tool_calls`.
**Test:** `uv run pytest tests/test_03_failures.py`
**Time:** about 10 minutes

## Concepts

### Why actions fail

`executor.execute` raises when:
- Claude asks for something invalid, like a coordinate off the edge of the
  screenshot, or a key name that doesn't exist;
- or the browser itself fails.

That's normal. An agent run shouldn't crash because of it. Instead you **tell
Claude** what went wrong and let it try something else.

### Stop the batch at the first failure

Say Claude sends this batch:

1. click the search box
2. type "laptops"
3. press Enter

If step 1 fails, focus is somewhere else, so typing "laptops" could go into
the wrong field and Enter could submit the wrong form. **Each later action
assumes the earlier ones worked.** So the docs say: run in order, and stop at
the first failure.

### But still answer every tool_use

Stopping early doesn't let you skip results. Every `tool_use` id needs a
`tool_result`, or the next request is a 400. That's Part 2's bug 6. So:

| Block | Result |
|---|---|
| Actions before the failure | normal result |
| The one that raised | `"content": f"Error: {err}"`, `"is_error": True` |
| Every one after it | `"content": NOT_EXECUTED`, `"is_error": True` (don't run it) |

All of them still carry `toolset_name: "computer"`, and `on_action` is still
called for each one, including the skipped ones.

```python
{"type": "tool_result", "tool_use_id": "toolu_00_1", "toolset_name": "computer",
 "content": "Error: coordinate[0] must be a number in [0, 1279], got 5000", "is_error": True}
```

The error text matters, because Claude reads it. "coordinate out of range"
lets it correct itself; a bare "Error" doesn't.

## Your task

In `process_tool_calls`, wrap `executor.execute` in `try/except Exception`.
Keep a `failed` flag:
- once it's set, don't call `execute`, and give each later block the
  `NOT_EXECUTED` result;
- an exception becomes an error result for that block, and is not raised
  out of `run_agent`.

## Run it

```bash
uv run pytest tests/test_01_first_request.py tests/test_02_running_actions.py tests/test_03_failures.py
```

That's the whole agent loop. Everything from here on is the executor, the code
that actually operates the browser.

## Check yourself

<details><summary>Why not just raise the exception and crash the run?</summary>

Most failures are things Claude can fix on its next try, like a slightly wrong
coordinate or an invalid key name. An error result keeps the run going and
tells Claude what to change. Crashing throws away all the progress so far.
</details>

<details><summary>Why `except Exception` and not a bare `except:`?</summary>

A bare `except` also catches `KeyboardInterrupt` (Ctrl-C) and `SystemExit`, so
you couldn't stop the agent.
</details>

Next: [Lesson 4: screenshots](04_screenshots.md)
