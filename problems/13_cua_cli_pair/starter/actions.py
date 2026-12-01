"""Level 2: turn computer-toolset tool_use blocks into browser actions.

Claude sends one tool_use block per action, e.g.
    {"type": "tool_use", "id": "toolu_...", "name": "left_click",
     "toolset_name": "computer", "input": {"coordinate": [512, 384]}}
Members and their inputs are listed in part1_build.md.
"""
from __future__ import annotations


def to_playwright_keys(combo: str) -> str:
    """Translate a key combo from Claude ("ctrl+s", "Return", "Page_Down") to Playwright ("Control+s", ...)."""
    raise NotImplementedError


class ComputerExecutor:
    def __init__(self, browser):
        self.browser = browser
        # TODO: work out the screenshot size Claude will see (self.image_size) and the scale factor

    def screenshot_block(self) -> dict:
        """A base64 PNG image content block of the current page, sized to fit the API limits."""
        raise NotImplementedError

    def execute(self, name: str, tool_input: dict) -> str | list[dict]:
        """Run one toolset member.

        Returns a string such as "OK" (or "X=.., Y=.." for cursor_position), or a list of
        content blocks for screenshot / zoom. Raises on unknown actions or bad input.
        """
        raise NotImplementedError
