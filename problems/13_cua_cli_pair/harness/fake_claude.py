"""A scripted stand-in for the Messages API, so the agent loop can be tested offline.

FakeClaude has the same `create(*, system, messages, tools)` interface as
`model.AnthropicModel`. Before answering, it checks the request against the
rules in the computer-use docs and raises FakeAPIError (the way the real API
returns a 400) when one is broken. Read the error messages: they are written
to point at the bug.

Script entries, one per API call:
    [("left_click", {"coordinate": [10, 20]}), ("screenshot", {})]
        -> an assistant turn with those tool_use blocks (stop_reason "tool_use")
    "All done."
        -> a final text answer (stop_reason "end_turn")
    {"content": [...], "stop_reason": "refusal"}
        -> a raw response, sent as given
    callable(ctx) -> any of the above
        -> decided at call time; ctx.image_size is the (w, h) of the latest
           screenshot in the conversation, handy for computing click targets.
"""
from __future__ import annotations

import base64
import binascii
import copy
import math
import struct
from dataclasses import dataclass, field
from typing import Any, Callable

TOOLSET_TYPE = "computer_toolset_20260801"
REJECTED_TOOLSET_KEYS = {"name", "display_width_px", "display_height_px", "display_number", "enable_zoom"}
MAGIC = {
    "image/png": b"\x89PNG\r\n\x1a\n",
    "image/jpeg": b"\xff\xd8\xff",
    "image/gif": b"GIF8",
    "image/webp": b"RIFF",
}
MAX_LONG_EDGE = 2576
MAX_VISUAL_TOKENS = 4784


class FakeAPIError(Exception):
    status_code = 400

    def __init__(self, message: str):
        super().__init__(f"400 invalid_request_error: {message}")


@dataclass
class Ctx:
    call_index: int
    image_size: tuple[int, int] | None
    messages: list = field(repr=False)


def png_size(data: bytes) -> tuple[int, int]:
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def decode_image_block(block: dict) -> tuple[bytes, str]:
    source = block.get("source") or {}
    if source.get("type") != "base64":
        raise FakeAPIError("image.source.type must be 'base64'")
    media_type = source.get("media_type")
    if media_type not in MAGIC:
        raise FakeAPIError(f"image.source.media_type {media_type!r} is not supported")
    data = source.get("data")
    if not isinstance(data, str):
        raise FakeAPIError(f"image.source.data must be a base64 string, got {type(data).__name__}")
    try:
        raw = base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError):
        raise FakeAPIError("image.source.data is not valid base64") from None
    if not raw.startswith(MAGIC[media_type]):
        raise FakeAPIError(f"image.source.media_type says {media_type} but the bytes are a different format")
    return raw, media_type


class FakeClaude:
    def __init__(self, script: list, *, think: bool = True, narrate: bool = True):
        self.script = list(script)
        self.think = think
        self.narrate = narrate
        self.requests: list[dict] = []
        self._sent: list[list[dict]] = []

    # ------------------------------------------------------------------ API
    def create(self, *, system: str, messages: list, tools: list) -> dict:
        self.requests.append(copy.deepcopy({"system": system, "messages": messages, "tools": tools}))
        self._check_tools(tools)
        image_size = self._check_messages(messages)

        idx = len(self._sent)
        spec: Any = self.script[idx] if idx < len(self.script) else "Done (script exhausted)."
        if callable(spec):
            spec = spec(Ctx(idx, image_size, messages))

        content: list[dict] = []
        if self.think:
            content.append({"type": "thinking", "thinking": "", "signature": f"sig_{idx}"})
        if isinstance(spec, dict):
            content += spec.get("content", [])
            stop_reason = spec["stop_reason"]
        elif isinstance(spec, str):
            content.append({"type": "text", "text": spec})
            stop_reason = "end_turn"
        else:
            if self.narrate:
                content.append({"type": "text", "text": f"I'll take {len(spec)} action(s)."})
            for j, (name, tool_input) in enumerate(spec):
                content.append({
                    "type": "tool_use",
                    "id": f"toolu_{idx:02d}_{j}",
                    "name": name,
                    "toolset_name": "computer",
                    "input": tool_input,
                })
            stop_reason = "tool_use"

        self._sent.append(copy.deepcopy(content))
        return {
            "id": f"msg_fake_{idx}",
            "type": "message",
            "role": "assistant",
            "model": "fake-claude",
            "content": content,
            "stop_reason": stop_reason,
            "usage": {"input_tokens": 0, "output_tokens": 0},
        }

    # ----------------------------------------------------------- validation
    def _check_tools(self, tools: list) -> None:
        toolsets = [t for t in tools if isinstance(t, dict) and t.get("type") == TOOLSET_TYPE]
        if len(toolsets) != 1:
            raise FakeAPIError(f"tools must declare exactly one {TOOLSET_TYPE!r} entry")
        bad = REJECTED_TOOLSET_KEYS & set(toolsets[0])
        if bad:
            raise FakeAPIError(f"{TOOLSET_TYPE}: unexpected field(s) {sorted(bad)}")

    def _check_messages(self, messages: list) -> tuple[int, int] | None:
        if not messages or messages[0].get("role") != "user":
            raise FakeAPIError("messages: first message must use the 'user' role")
        if messages[-1].get("role") != "user":
            raise FakeAPIError("messages: the final message must use the 'user' role")
        for i in range(1, len(messages)):
            if messages[i].get("role") == messages[i - 1].get("role"):
                raise FakeAPIError(f"messages.{i}: roles must alternate between 'user' and 'assistant'")

        assistant_turns = [m for m in messages if m["role"] == "assistant"]
        if len(assistant_turns) != len(self._sent):
            raise FakeAPIError(
                f"messages: expected {len(self._sent)} assistant turn(s) from earlier responses, "
                f"found {len(assistant_turns)}")
        for k, (turn, sent) in enumerate(zip(assistant_turns, self._sent)):
            if turn.get("content") != sent:
                raise FakeAPIError(
                    f"assistant turn {k} differs from the response the API returned "
                    "(blocks were dropped, reordered or edited; pass response content back unchanged)")

        image_size = None
        for i, msg in enumerate(messages):
            if msg["role"] == "assistant":
                tool_ids = [b["id"] for b in msg["content"] if b.get("type") == "tool_use"]
                if tool_ids:
                    self._check_tool_results(i, tool_ids, messages[i + 1])
            else:
                size = self._check_user_content(i, msg)
                image_size = size or image_size
        return image_size

    def _check_tool_results(self, i: int, tool_ids: list[str], reply: dict) -> None:
        content = reply.get("content")
        if not isinstance(content, list):
            raise FakeAPIError(f"messages.{i + 1}: tool_use ids {tool_ids} were found without tool_result blocks immediately after")
        results = [b for b in content if b.get("type") == "tool_result"]
        if content[: len(results)] != results:
            raise FakeAPIError(f"messages.{i + 1}: tool_result blocks must come first in the content array")
        answered = [r.get("tool_use_id") for r in results]
        missing = [t for t in tool_ids if t not in answered]
        if missing:
            raise FakeAPIError(f"messages.{i + 1}: tool_use ids {missing} were found without tool_result blocks immediately after")
        extra = [a for a in answered if a not in tool_ids]
        if extra:
            raise FakeAPIError(f"messages.{i + 1}: unexpected tool_use_id {extra} in tool_result blocks")
        for r in results:
            if r.get("toolset_name") != "computer":
                raise FakeAPIError(
                    f"messages.{i + 1}: tool_result for {r.get('tool_use_id')} must echo toolset_name 'computer'")

    def _check_user_content(self, i: int, msg: dict) -> tuple[int, int] | None:
        content = msg.get("content")
        if isinstance(content, str):
            return None
        size = None
        for block in content:
            kind = block.get("type")
            nested = [block]
            if kind == "tool_result":
                inner = block.get("content", "")
                if isinstance(inner, str):
                    continue
                for b in inner:
                    if b.get("type") not in ("text", "image"):
                        raise FakeAPIError(f"messages.{i}: tool_result content blocks must be text or image")
                nested = inner
            for b in nested:
                if b.get("type") == "image":
                    size = self._check_image(i, b) or size
        return size

    def _check_image(self, i: int, block: dict) -> tuple[int, int] | None:
        raw, media_type = decode_image_block(block)
        if media_type != "image/png":
            return None
        w, h = png_size(raw)
        tokens = math.ceil(w / 28) * math.ceil(h / 28)
        if max(w, h) > MAX_LONG_EDGE or tokens > MAX_VISUAL_TOKENS:
            raise FakeAPIError(
                f"messages.{i}: image is {w}x{h} ({tokens} visual tokens); the limit is "
                f"{MAX_LONG_EDGE}px on the long edge and {MAX_VISUAL_TOKENS} visual tokens")
        return w, h


ScriptEntry = list | str | dict | Callable[[Ctx], Any]
