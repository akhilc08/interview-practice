"""Level 4: the real Messages API client, and the request pieces the loop sends."""
from __future__ import annotations

TOOLS: list[dict] = []  # TODO: declare the computer toolset


def build_system_prompt(url: str, image_size: tuple[int, int]) -> str:
    raise NotImplementedError


class AnthropicModel:
    """Same interface as harness.fake_claude.FakeClaude: create(...) returns the response as a dict."""

    def __init__(self, model: str = "claude-opus-5-5", effort: str | None = None, max_tokens: int = 16000):
        raise NotImplementedError

    def create(self, *, system: str, messages: list, tools: list) -> dict:
        raise NotImplementedError
