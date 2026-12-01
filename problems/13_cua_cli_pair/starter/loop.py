"""Level 3: the observe -> predict -> act loop."""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import TOOLS

NOT_EXECUTED = "Not executed: an earlier computer action in this turn failed."


@dataclass
class AgentResult:
    status: str  # "done" | "max_iterations" | "refusal" | "max_tokens"
    final_text: str
    iterations: int
    messages: list = field(repr=False)


def process_tool_calls(content: list[dict], executor, on_action=None) -> list[dict]:
    """Run the tool_use blocks in `content` in order and return one tool_result per block.

    on_action(name, tool_input, tool_result) is called after each block, if given.
    """
    raise NotImplementedError


def run_agent(client, task: str, executor, *, system: str = "", max_iterations: int = 25,
              on_action=None) -> AgentResult:
    """client.create(system=..., messages=..., tools=TOOLS) -> response dict."""
    raise NotImplementedError
