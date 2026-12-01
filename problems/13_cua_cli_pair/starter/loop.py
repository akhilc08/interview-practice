"""The observe -> predict -> act loop. Lessons 1-3.

Lesson 1: run_agent, first request and a response that ends the run
Lesson 2: process_tool_calls (happy path) and the loop
Lesson 3: process_tool_calls when an action fails
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import TOOLS

NOT_EXECUTED = "Not executed: an earlier computer action in this turn failed."


@dataclass
class AgentResult:
    status: str        # "done" | "max_iterations" | "refusal" | "max_tokens"
    final_text: str    # Claude's text from the last response ("" if there was none)
    iterations: int    # how many times client.create was called
    messages: list = field(repr=False)  # the whole conversation, for logging


def process_tool_calls(content: list[dict], executor, on_action=None) -> list[dict]:
    """Run every tool_use block in `content`, in order. Return one tool_result per block.

    content:   the `content` list of Claude's response (thinking, text and tool_use blocks)
    executor:  has execute(name, input) -> "OK" | "X=.., Y=.." | [image_block]; may raise
    on_action: if given, call on_action(name, input, tool_result) after each block
    """
    raise NotImplementedError("Lesson 2")


def run_agent(client, task: str, executor, *, system: str = "", max_iterations: int = 25,
              on_action=None) -> AgentResult:
    """Run the agent until Claude stops asking for actions, or until max_iterations model calls.

    client:   has create(system=..., messages=..., tools=...) -> response dict (FakeClaude in tests)
    executor: has screenshot_block() -> image block, and execute(name, input)
    """
    raise NotImplementedError("Lesson 1")
