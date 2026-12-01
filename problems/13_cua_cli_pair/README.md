# Build a computer-use agent CLI

Practice for a 45-minute pair-programming round: "build a simple CLI tool that
runs a computer-use agent on a website, then debug it." It's based on the
[Claude computer use docs](https://platform.claude.com/docs/en/agents-and-tools/tool-use/computer-use-tool).

You'll build a working agent one piece at a time. Each lesson explains the
idea first, with real JSON and real numbers, then has you write a small piece
and run its tests. After that, Part 2 hands you a broken copy to debug from
user bug reports.

## Setup

```bash
cd problems/13_cua_cli_pair
uv sync
uv run playwright install chromium      # one time, ~100 MB
```

Open this folder, not the repo root, in your editor so it finds `.venv`.

## The course

| # | Lesson | You write | Test file | Time |
|---|---|---|---|---|
| 0 | [How it works](lessons/00_how_it_works.md) | nothing: read an annotated conversation | | 10 min |
| 1 | [The first request](lessons/01_first_request.md) | `TOOLS`, start of `run_agent` | `test_01_first_request.py` | 15 |
| 2 | [Running actions](lessons/02_running_actions.md) | `process_tool_calls`, the loop | `test_02_running_actions.py` | 20 |
| 3 | [When actions fail](lessons/03_when_actions_fail.md) | error handling in a batch | `test_03_failures.py` | 10 |
| 4 | [Screenshots](lessons/04_screenshots.md) | `scaling.py`, `screenshot_block` | `test_04_screenshots.py` | 25 |
| 5 | [Clicking](lessons/05_clicking.md) | coordinate mapping, clicks | `test_05_clicking.py` | 25 |
| 6 | [The keyboard](lessons/06_keyboard.md) | `type`, `key`, key names | `test_06_keyboard.py` | 15 |
| 7 | [Scroll, drag and the rest](lessons/07_more_actions.md) | the remaining actions | `test_07_more_actions.py` | 20 |
| 8 | [Watch it, break it](lessons/08_end_to_end.md) | nothing: watch it run, then break it on purpose | `test_08_end_to_end.py` | 20 |
| 9 | [The CLI and the real API](lessons/09_cli.md) | `cli.py`, `model.py` | `test_09_cli.py` | 25 |
| | [Part 2: debug](part2_debug.md) | Round 1: 12 classic bugs (drill). Round 2: 8 bugs the lessons don't cover (mock) | all, with `--impl buggy` / `buggy2` | 25 + 40 |

Lessons 1-3 build the agent loop against a fake Claude and a fake browser, so
you understand the loop before touching any pixels. Lessons 4-7 build the part
that actually operates the browser.

```bash
uv run pytest tests/test_01_first_request.py     # one lesson
uv run pytest                                    # everything (tests starter/ by default)
uv run python -m harness.watch                   # watch your agent work (after lesson 7)
```

[`lessons/reference.md`](lessons/reference.md) is a one-page summary of the
docs to review the night before.

## How the pieces fit

```
starter/
  loop.py      the conversation: send, read the reply, run the actions, repeat   (you)
  scaling.py   screenshot size limits, and screenshot px -> CSS px              (you)
  actions.py   turns Claude's actions into Browser calls                        (you)
  browser.py   Playwright wrapper that drives Chrome                            (given)
  model.py     TOOLS, the system prompt, the real API client                    (you)
  cli.py       the cua command                                                  (you)
harness/
  fake_claude.py   a scripted Claude that rejects requests breaking the API's rules
  watch.py         runs your agent in a visible browser and prints every step
  site/index.html  the target site: login, todo list, scroll, drag, click marker
buggy/             Part 2, round 1: a complete version with 12 planted bugs
buggy2/            Part 2, round 2: 8 subtler bugs
```

Everything runs offline. FakeClaude stands in for the API and returns 400-style
errors with messages that name the rule you broke, so read them.
