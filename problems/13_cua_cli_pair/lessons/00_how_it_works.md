# Lesson 0: How a computer-use agent works

**Read only, about 10 minutes. No code.**

## The idea

Claude can't see your screen or move your mouse. It only reads and writes
messages. Your program is its eyes and hands:

1. **Observe.** Your program takes a screenshot and sends it to Claude.
2. **Predict.** Claude looks at it and replies with the actions it wants, such as
   "click at (190, 124)" and "type alice".
3. **Act.** Your program performs those actions in a real browser, then reports
   back what happened. Usually that includes a new screenshot.

This repeats until Claude replies without asking for any actions. That reply
means it thinks the task is done.

```
            ┌────────────── loop.py ───────────────┐
            │                                      │
  screenshot│   messages ──► Claude ──► actions    │
   (eyes)   │      ▲                       │       │
            │      │                       ▼       │
            │  tool results ◄── actions.py ──► browser.py ──► Chrome
            │                  (translator)      (hands)
            └──────────────────────────────────────┘
```

## What each file does

| File | Role | Who writes it |
|---|---|---|
| `loop.py` | The conversation: send, read the reply, run the actions, repeat | you (lessons 1-3) |
| `scaling.py` | Fits screenshots under the API's size limits and maps coordinates back | you (lesson 4) |
| `actions.py` | Turns "left_click at [190, 124]" into a real mouse click | you (lessons 4-7) |
| `browser.py` | Calls Playwright, the library that controls Chrome | given |
| `model.py` | The real API client, plus the tool declaration | you (lessons 1 and 9) |
| `cli.py` | The `cua` command | you (lesson 9) |
| `harness/fake_claude.py` | A pretend Claude for tests. It follows the API's rules and returns a 400 when you break one | given |

## A real conversation, annotated

The task: "Sign in as alice". Here are the two requests and two responses.
Image data is shortened to `...`.

### Request 1 (you send this)

```jsonc
{
  "model": "claude-opus-5-5",
  "system": "You are operating a browser... Screenshots are 1280x800 pixels...",
  "tools": [{"type": "computer_toolset_20260801"}],   // "you have a computer"
  "messages": [
    {"role": "user", "content": [
      {"type": "text", "text": "Sign in as alice"},     // the task first...
      {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "iVBORw0..."}}
    ]}                                                  // ...then what the screen looks like
  ]
}
```

### Response 1 (Claude sends this back)

```jsonc
{
  "stop_reason": "tool_use",                // "I want you to run some tools"
  "content": [
    {"type": "thinking", "thinking": "", "signature": "EuYBCkQ..."},   // private reasoning
    {"type": "text", "text": "I'll click the username field and type alice."},
    {"type": "tool_use", "id": "toolu_01", "name": "left_click", "toolset_name": "computer",
     "input": {"coordinate": [190, 124]}},
    {"type": "tool_use", "id": "toolu_02", "name": "type", "toolset_name": "computer",
     "input": {"text": "alice"}},
    {"type": "tool_use", "id": "toolu_03", "name": "screenshot", "toolset_name": "computer",
     "input": {}}
  ]
}
```

Claude asked for three actions in one reply. That's called a **batch**. Your
program runs them in order: click, type, screenshot.

### Request 2 (you send this)

The API doesn't remember anything between requests, so you send **the whole
conversation again**, plus your new message at the end:

```jsonc
"messages": [
  {"role": "user", "content": [ ...task and screenshot, same as before... ]},
  {"role": "assistant", "content": [ ...response 1's content, exactly as it came back... ]},
  {"role": "user", "content": [                    // one message holding all the results
    {"type": "tool_result", "tool_use_id": "toolu_01", "toolset_name": "computer", "content": "OK"},
    {"type": "tool_result", "tool_use_id": "toolu_02", "toolset_name": "computer", "content": "OK"},
    {"type": "tool_result", "tool_use_id": "toolu_03", "toolset_name": "computer",
     "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "iVBORw0..."}}]}
  ]}
]
```

### Response 2

```jsonc
{
  "stop_reason": "end_turn",
  "content": [
    {"type": "thinking", "thinking": "", "signature": "Ep4CCkQ..."},
    {"type": "text", "text": "I signed in as alice. The page now says 'Hello, alice'."}
  ]
}
```

There are no `tool_use` blocks, so the run is over.

## The five facts everything else builds on

1. **The API keeps no state between requests.** Every request carries the whole
   conversation. That's why the history has to be exactly right.
2. **A response is a list of content blocks.** Each block is `thinking`, `text`
   or `tool_use`. One response can contain all three.
3. **Every `tool_use` has an `id`, and you must answer each one** with a
   `tool_result` that has the same `tool_use_id`. If any id goes unanswered,
   the next request fails with a 400.
4. **"Done" means no `tool_use` blocks.** It does not mean "has text". Claude
   often explains what it's about to do in the same reply as the actions.
5. **Coordinates are pixels of the screenshot you sent.** If the screenshot
   isn't the same size as the browser, you have to convert them. That's lessons 4 and 5.

## Check yourself

<details><summary>1. Why does request 2 include Claude's own response 1?</summary>

The API keeps no state. Without it, Claude would see results for tool calls
it doesn't remember making, and the API rejects that.
</details>

<details><summary>2. Claude replies with a text block "I'll click Sign in" and one tool_use. Is the task done?</summary>

No. There's a `tool_use`, so you run it and keep going. Treating any text as
"done" is a classic bug, and it's one of the bugs in Part 2.
</details>

<details><summary>3. Claude asked for 3 actions and the 2nd one crashed. How many tool_results do you send?</summary>

Three. One for the action that worked, an error for the one that crashed, and
a "not executed" error for the one you skipped. Lesson 3 covers this.
</details>

<details><summary>4. Where does the thinking block go in request 2?</summary>

Back in the assistant message, unchanged, even though its text is empty. The
`signature` lets the API check that the history wasn't edited.
</details>

Next: [Lesson 1: the first request](01_first_request.md)
