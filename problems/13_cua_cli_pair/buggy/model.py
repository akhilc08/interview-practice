"""The real Messages API client, and the request pieces the loop sends."""
from __future__ import annotations

TOOLS = [{"type": "computer_toolset_20260801"}]


def build_system_prompt(url: str, image_size: tuple[int, int]) -> str:
    w, h = image_size
    return (
        f"You are operating a Chromium browser tab that has {url} open. "
        f"Screenshots are {w}x{h} pixels and coordinates use that space, origin at the top left. "
        "There is no address bar; navigate by interacting with the page. "
        "After each step, take a screenshot and carefully evaluate if you have achieved the right outcome. "
        "End each group of actions with a screenshot so you can verify the result before continuing. "
        "When the task is complete, reply with a one-paragraph summary and no tool calls."
    )


class AnthropicModel:
    def __init__(self, model: str = "claude-opus-5-5", effort: str | None = None, max_tokens: int = 16000):
        import anthropic

        self._client = anthropic.Anthropic()
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens

    def create(self, *, system: str, messages: list, tools: list) -> dict:
        kwargs = {}
        if self.effort:
            kwargs["output_config"] = {"effort": self.effort}
        response = self._client.messages.create(
            model=self.model, max_tokens=self.max_tokens, system=system,
            messages=messages, tools=tools, **kwargs,
        )
        return response.model_dump(mode="json", exclude_none=True)
