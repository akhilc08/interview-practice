"""Level 4: cua, run a Claude computer-use agent against a website."""
from __future__ import annotations


def main(argv: list[str] | None = None, client=None) -> int:
    """Parse argv, open the browser, run the agent, print the result, return an exit code.

    `client` lets tests inject FakeClaude; when None, build a model.AnthropicModel.
    """
    raise NotImplementedError
