"""The observe -> predict -> act loop."""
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
    results = []
    failed = False
    for block in content:
        if block.get("type") != "tool_use":
            continue
        result = {"type": "tool_result", "tool_use_id": block["id"], "toolset_name": "computer"}
        if block.get("toolset_name") != "computer":
            result.update(content=f"Error: unknown tool {block.get('name')!r}", is_error=True)
        elif failed:
            result.update(content=NOT_EXECUTED, is_error=True)
        else:
            try:
                result["content"] = executor.execute(block["name"], block.get("input") or {})
            except Exception as err:
                result.update(content=f"Error: {err}", is_error=True)
                failed = True
        if on_action:
            on_action(block["name"], block.get("input") or {}, result)
        results.append(result)
    return results


def final_text(content: list[dict]) -> str:
    return "\n".join(b["text"] for b in content if b.get("type") == "text").strip()


def run_agent(client, task: str, executor, *, system: str = "", max_iterations: int = 25,
              on_action=None) -> AgentResult:
    messages = [{"role": "user", "content": [{"type": "text", "text": task}, executor.screenshot_block()]}]
    for i in range(1, max_iterations + 1):
        response = client.create(system=system, messages=messages, tools=TOOLS)
        content = response["content"]
        messages.append({"role": "assistant", "content": content})
        stop = response.get("stop_reason")
        if stop == "refusal":
            return AgentResult(stop, final_text(content), i, messages)
        results = process_tool_calls(content, executor, on_action)
        if not results:
            return AgentResult("done", final_text(content), i, messages)
        messages.append({"role": "user", "content": results})
        # give Claude a fresh look at the page after every batch, so it never works from a stale view
        messages.append({"role": "user", "content": [executor.screenshot_block()]})
    return AgentResult("max_iterations", "", max_iterations, messages)
