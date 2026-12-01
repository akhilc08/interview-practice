# Lesson 1: The first request

**You'll write:** `TOOLS` in `starter/model.py`, and the first half of `run_agent` in `starter/loop.py`.
**Test:** `uv run pytest tests/test_01_first_request.py`
**Time:** about 15 minutes

By the end you can send the first request and handle a reply that ends the run.
Lesson 2 handles replies that ask for actions.

## Concepts

### Declaring the tool

Claude only uses tools you tell it about. For computer use, one entry turns on
all 17 actions (`left_click`, `type`, `screenshot`, ...):

```python
TOOLS = [{"type": "computer_toolset_20260801"}]
```

That's the whole declaration for the current version. The older versions
(`computer_20250124` and `computer_20251124`) needed `name`,
`display_width_px` and `display_height_px`. The new toolset **rejects** those
fields with a 400. If an interviewer's starter code uses an older version,
the README's reference sheet shows what changes.

### The client: a real one and a fake one

`run_agent` never imports the Anthropic SDK. It's handed a `client` with one
method:

```python
response = client.create(system=system, messages=messages, tools=TOOLS)
```

- **In tests,** `client` is `FakeClaude`. It plays back a scripted list of
  responses and checks your request the way the real API does.
- **In lesson 9,** `AnthropicModel` wraps the real SDK and has the same method.

This is called **dependency injection**: the loop takes the thing it talks to
as an argument instead of creating it. That's the reason the whole loop can be
tested offline and for free. It's worth saying out loud in an interview.

`response` is a plain dict:

```python
{
  "content": [ {"type": "thinking", ...}, {"type": "text", "text": "All done."} ],
  "stop_reason": "end_turn",
  ...  # id, model, usage: ignore these
}
```

### `stop_reason`: why Claude stopped writing

| Value | Meaning | What you do |
|---|---|---|
| `"tool_use"` | It wants you to run tools | Run them (lesson 2) |
| `"end_turn"` | It finished its reply | Done, if there are no tool_use blocks |
| `"refusal"` | It declined the task | Stop with status `"refusal"` |
| `"max_tokens"` | It ran out of output space mid-reply | Stop with status `"max_tokens"`; the reply may be cut off mid-action |

### The message list

`messages` is the conversation so far. Each message is
`{"role": "user" | "assistant", "content": [blocks]}`, and the roles alternate.
The first message is yours, and it holds the task **followed by** a screenshot:

```python
[{"type": "text", "text": task}, executor.screenshot_block()]
```

The docs say putting the instruction before the image makes clicks more
accurate.

After each response, append Claude's turn **exactly as it came back**:

```python
messages.append({"role": "assistant", "content": response["content"]})
```

Don't filter it, rebuild it, or drop the empty-looking `thinking` block. On
Opus 5.5 the API checks the thinking signatures against the history, and
editing earlier turns gets rejected. FakeClaude enforces this too.

## Your task

**1. In `model.py`,** set `TOOLS`.

**2. In `loop.py`,** write `run_agent` to handle one model call:

```
messages = [first user message: task text, then screenshot]
response = client.create(system=..., messages=..., tools=TOOLS)
append the assistant message, unchanged

if stop_reason is "refusal" or "max_tokens":
    return AgentResult(stop_reason, <text>, 1, messages)
if there are no tool_use blocks in the content:
    return AgentResult("done", <text>, 1, messages)
# tool_use blocks: lesson 2
```

`<text>` means the text of every `{"type": "text"}` block in `content`, joined
with `"\n"`. Write a small helper for it, because you'll use it again.

Example: a response with content `[thinking, {"type": "text", "text": "All done."}]`
gives `AgentResult(status="done", final_text="All done.", iterations=1, messages=[user, assistant])`.

## Run it

```bash
uv run pytest tests/test_01_first_request.py
```

When FakeClaude rejects a request, the test fails with a message like
`FakeAPIError: 400 invalid_request_error: assistant turn 0 differs from the response the API returned`.
Read the message: it names the rule you broke.

## Check yourself

<details><summary>Why does run_agent take `client` as a parameter instead of creating an Anthropic client itself?</summary>

So tests can pass in FakeClaude: no network, no cost, and deterministic. It
also lets the CLI choose the model and effort settings in one place.
</details>

<details><summary>What would happen if you rebuilt the assistant message with only the text and tool_use blocks?</summary>

You'd drop the thinking block. On Opus 5.5 the next request is rejected for
editing history. In FakeClaude you get "assistant turn 0 differs from the
response the API returned". That's Part 2's bug 7.
</details>

Next: [Lesson 2: running actions](02_running_actions.md)
