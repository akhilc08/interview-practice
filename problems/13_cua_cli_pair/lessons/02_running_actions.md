# Lesson 2: Running actions and looping

**You'll write:** `process_tool_calls` (without error handling) and the loop in `run_agent`.
**Test:** `uv run pytest tests/test_02_running_actions.py` (and keep `test_01` passing)
**Time:** about 20 minutes

## Concepts

### A tool_use block

```python
{"type": "tool_use", "id": "toolu_00_0", "name": "left_click", "toolset_name": "computer",
 "input": {"coordinate": [190, 124]}}
```

- `name` is the action. It's one of the 17 toolset members.
- `input` holds that action's arguments.
- `id` is what your result must point back to.

### The executor

You don't run actions yourself in `loop.py`. You hand them to the executor:

```python
out = executor.execute(block["name"], block["input"])
```

It returns one of three things:
- `"OK"`, for most actions;
- a text answer, `"X=512, Y=384"`, for `cursor_position`;
- a list containing one image block, for `screenshot` and `zoom`.

In these tests the executor is a `FakeExecutor` (see `tests/conftest.py`). It
records the actions it was asked to run and returns those values, without a
browser. You'll write the real one in lessons 4 to 7.

### A tool_result block

```python
{"type": "tool_result",
 "tool_use_id": "toolu_00_0",     # the id of the tool_use you're answering
 "toolset_name": "computer",      # required for toolset tools: echo it back
 "content": out}                  # whatever execute returned: "OK" or [image_block]
```

`content` can be a string or a list of blocks, and the API accepts both. Pass
along whatever `execute` returned.

**`toolset_name` is easy to forget.** Without it the API returns a 400, and so
does FakeClaude: `tool_result for toolu_00_0 must echo toolset_name 'computer'`.
That's Part 2's bug 5.

### All results go back in one message

If Claude asked for 3 actions, you send **one** user message with 3
`tool_result` blocks, in the same order. Don't send three separate messages.
Roles must alternate, and every `tool_use` must be answered in the message
right after it.

### The loop

```
for each iteration, up to max_iterations:
    response = client.create(...)
    append the assistant message, unchanged
    stop on refusal or max_tokens              (lesson 1)
    results = process_tool_calls(response["content"], executor, on_action)
    if there are no results: return "done"     (lesson 1's check, now more general)
    append {"role": "user", "content": results}
return "max_iterations"
```

`max_iterations` is a cost limit: each call sends every screenshot so far.
`max_iterations=3` must mean exactly **3** model calls, no more. An
off-by-one here costs real money, which is Part 2's bug 8.

`iterations` in the result is the number of model calls made.

## Your task

1. **Write `process_tool_calls(content, executor, on_action=None)`:** for each
   block in `content` whose `type` is `"tool_use"`, call `executor.execute`,
   build a `tool_result`, and add it to a list. Skip the other block types
   (thinking, text). If `on_action` was given, call
   `on_action(block["name"], block["input"], result)` after each block.
   Return the list.
2. **Turn `run_agent` into the loop** above.

Ignore exceptions for now; that's lesson 3.

## Run it

```bash
uv run pytest tests/test_01_first_request.py tests/test_02_running_actions.py
```

## Check yourself

<details><summary>Response: [thinking, text "I'll take 2 action(s).", tool_use, tool_use]. What do you send next?</summary>

One user message holding two tool_results, in the same order as the
tool_uses, each with `toolset_name: "computer"`. The text block doesn't end the
run.
</details>

<details><summary>Why does every request get more expensive as the run goes on?</summary>

Every request resends the whole conversation, including every screenshot so
far. Each screenshot is about 1,000 to 1,800 input tokens, and the toolset
definition adds about 4,500 per request. That's why the iteration cap matters,
and why long runs eventually need history trimming or compaction. You can't
simply delete old screenshots on Opus 5.5, though, because that edits history.
</details>

Next: [Lesson 3: when actions fail](03_when_actions_fail.md)
