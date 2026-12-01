# Part 2: Debug the CLI

**Suggested time: 40 min. No AI. The doc and the README cheat sheet are allowed.**

A teammate shipped `buggy/`, a complete `cua` CLI. Users are unhappy. The
tests in `tests/` describe the correct behavior (the spec is in `part1_build.md`).

```bash
uv run pytest --impl buggy -x          # stop at the first failure
uv run pytest --impl buggy tests/test_3_loop.py -x
```

There are **12 bugs**, spread across `scaling.py`, `actions.py`, `browser.py`
and `loop.py`. Make small, targeted fixes and put a one-line `# BUG:` comment
above each one. **Only change a line if you can say which input makes it
misbehave.** Some bugs hide behind others, so a test can go from one failure
message to another as you fix things.

Interview habit to practice: before touching code, say what you think the
symptom means in terms of the CUA loop (observe, predict, act), then find
evidence for it (a failing assertion, a FakeClaude 400, a printout).

## Bug reports from users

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
<summary>Hints (open one at a time)</summary>

- Bugs 1, 7 and 8 are all in `run_agent`. Compare it line by line with the doc's `sampling_loop`.
- Bugs 5 and 6 are in `process_tool_calls`. Compare it with the doc's version, field by field.
- Bugs 2, 3 and 12 are all about three coordinate spaces: CSS px, device px (CSS times DPR), and screenshot px (device times scale).
- Bug 11: which case are the `KEY_ALIASES` keys in?
- Bug 10: Playwright has two keyboard methods, and only one of them takes arbitrary text.
</details>

## Debrief questions (answer out loud)

- Why does the doc say to stop at the first failure in a batch instead of running the rest?
- Why must thinking blocks be sent back unchanged, even when their text is empty?
- What would you change for a 1920x1080 viewport at DPR 2? What is `get_scale_factor` then?
- Name two ways a malicious page could hijack this agent, and one mitigation for each.
