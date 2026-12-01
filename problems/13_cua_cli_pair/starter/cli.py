"""cua: run a Claude computer-use agent against a website. Lesson 9.

    cua TASK --url URL [--max-steps 25] [--width 1280] [--height 800] [--dpr 1.0]
             [--headed] [--model claude-opus-5-5] [--effort low|medium|high|xhigh|max] [--log-dir DIR]
"""
from __future__ import annotations


def main(argv: list[str] | None = None, client=None) -> int:
    """Parse argv, open the browser, run the agent, print the result, return an exit code.

    `client` lets tests inject FakeClaude; when None, build a model.AnthropicModel.
    """
    raise NotImplementedError("Lesson 9")
