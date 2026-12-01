"""What the loop sends to the API, and the real API client.

Lesson 1: TOOLS
Lesson 9: build_system_prompt, AnthropicModel
"""
from __future__ import annotations

TOOLS: list[dict] = []  # Lesson 1: declare the computer toolset


def build_system_prompt(url: str, image_size: tuple[int, int]) -> str:
    """Lesson 9. Must mention the url and the screenshot size as WxH, e.g. "1280x800"."""
    raise NotImplementedError("Lesson 9")


class AnthropicModel:
    """Lesson 9. Same interface as harness.fake_claude.FakeClaude: create(...) returns the response as a dict."""

    def __init__(self, model: str = "claude-opus-5-5", effort: str | None = None, max_tokens: int = 16000):
        raise NotImplementedError("Lesson 9")

    def create(self, *, system: str, messages: list, tools: list) -> dict:
        raise NotImplementedError("Lesson 9")
