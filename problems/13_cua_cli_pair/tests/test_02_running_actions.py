"""Lesson 2: run the actions Claude asks for, send the results back, and loop."""
from conftest import run


def test_narration_before_actions_does_not_end_the_run(impl):
    # FakeClaude puts a text block ("I'll take 2 action(s).") before the tool_use blocks.
    result, fake, ex = run(impl, [[("left_click", {"coordinate": [1, 1]}), ("screenshot", {})], "Finished."])
    assert ex.calls == ["left_click", "screenshot"], \
        "a response with tool_use blocks is not finished, even if it also contains text"
    assert result.status == "done" and result.final_text == "Finished."
    assert len(fake.requests) == 2


def test_results_go_back_in_one_user_message(impl):
    _, fake, _ = run(impl, [[("mouse_move", {"coordinate": [1, 1]}), ("screenshot", {})], "ok"])
    last = fake.requests[1]["messages"][-1]
    assert last["role"] == "user"
    assert [b["tool_use_id"] for b in last["content"]] == ["toolu_00_0", "toolu_00_1"], \
        "one tool_result per tool_use, in the same order, all in one user message"
    assert all(b["toolset_name"] == "computer" for b in last["content"])
    shot = last["content"][1]["content"]
    assert isinstance(shot, list) and shot[0]["type"] == "image", \
        "a screenshot's result content is the list of image blocks execute() returned"


def test_process_tool_calls_alone(impl):
    from conftest import FakeExecutor
    content = [
        {"type": "thinking", "thinking": "", "signature": "s"},
        {"type": "text", "text": "Clicking."},
        {"type": "tool_use", "id": "toolu_a", "name": "left_click", "toolset_name": "computer",
         "input": {"coordinate": [5, 5]}},
    ]
    ex = FakeExecutor()
    results = impl.loop.process_tool_calls(content, ex)
    assert ex.calls == ["left_click"]
    assert len(results) == 1
    r = results[0]
    assert r["type"] == "tool_result" and r["tool_use_id"] == "toolu_a" and r["toolset_name"] == "computer"
    assert not r.get("is_error")


def test_many_turns_keep_history_intact(impl):
    script = [[("screenshot", {})], [("key", {"text": "Tab"})], [("screenshot", {})], "done"]
    result, fake, _ = run(impl, script)
    assert result.status == "done"
    assert result.iterations == 4
    assert len(fake.requests) == 4
    assert len(result.messages) == 8, "first user turn + 3 x (assistant, tool results) + final assistant"


def test_stops_at_max_iterations(impl):
    result, fake, ex = run(impl, [[("screenshot", {})]] * 10, max_iterations=3)
    assert result.status == "max_iterations"
    assert len(fake.requests) == 3, f"max_iterations=3 must mean 3 model calls, made {len(fake.requests)}"
    assert result.iterations == 3
    assert ex.calls == ["screenshot"] * 3
