"""Lesson 1: the first request, and a response that ends the run."""
from conftest import run
from harness.fake_claude import REJECTED_TOOLSET_KEYS, TOOLSET_TYPE


def test_tools_declares_the_computer_toolset(impl):
    tools = impl.model.TOOLS
    toolsets = [t for t in tools if t.get("type") == TOOLSET_TYPE]
    assert len(toolsets) == 1, f"TOOLS needs exactly one {{'type': '{TOOLSET_TYPE}'}} entry, got {tools!r}"
    bad = REJECTED_TOOLSET_KEYS & set(toolsets[0])
    assert not bad, f"the toolset rejects {sorted(bad)}; those belong to the older computer_2025xxxx tools"


def test_first_message_is_task_then_screenshot(impl):
    _, fake, _ = run(impl, ["Nothing to do."])
    first = fake.requests[0]["messages"][0]
    assert first["role"] == "user"
    assert first["content"][0] == {"type": "text", "text": "Sign in as alice"}, \
        "the first content block should be the task as a text block"
    assert first["content"][1]["type"] == "image", "the second content block should be the screenshot"


def test_system_and_tools_are_sent(impl):
    _, fake, _ = run(impl, ["Nothing to do."])
    assert fake.requests[0]["system"] == "sys", "pass run_agent's `system` argument straight through"
    assert fake.requests[0]["tools"] == impl.model.TOOLS


def test_text_only_answer_ends_the_run(impl):
    result, fake, ex = run(impl, ["All done."])
    assert result.status == "done"
    assert result.final_text == "All done.", "final_text is the response's text blocks joined together"
    assert result.iterations == 1, "iterations counts model calls"
    assert len(fake.requests) == 1 and ex.calls == []


def test_assistant_turn_is_stored_unchanged(impl):
    result, fake, _ = run(impl, ["All done."])
    assert [m["role"] for m in result.messages] == ["user", "assistant"], \
        "result.messages should be the whole conversation, including Claude's reply"
    sent = fake._sent[0]
    assert result.messages[1]["content"] == sent, \
        "store response['content'] exactly as returned, thinking block included"


def test_refusal_stops(impl):
    result, _, ex = run(impl, [{"content": [], "stop_reason": "refusal"}])
    assert result.status == "refusal" and ex.calls == []


def test_max_tokens_stops(impl):
    cut_off = {"content": [{"type": "text", "text": "I'll click the"}], "stop_reason": "max_tokens"}
    result, _, ex = run(impl, [cut_off])
    assert result.status == "max_tokens" and ex.calls == []
