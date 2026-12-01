"""Lesson 3: when an action fails partway through a batch."""
from conftest import FakeExecutor, run


def test_failure_halts_the_rest_of_the_batch(impl):
    ex = FakeExecutor(fail_on={"key"})
    script = [[("left_click", {"coordinate": [1, 1]}), ("key", {"text": "x"}), ("type", {"text": "hi"})], "ok"]
    result, fake, _ = run(impl, script, executor=ex)
    assert ex.calls == ["left_click", "key"], "after an action fails, don't run the rest of the batch"
    blocks = fake.requests[1]["messages"][-1]["content"]
    assert [b["tool_use_id"] for b in blocks] == ["toolu_00_0", "toolu_00_1", "toolu_00_2"], \
        "every tool_use still needs a tool_result, including the ones you skipped"
    assert [b.get("is_error", False) for b in blocks] == [False, True, True]
    assert all(b["toolset_name"] == "computer" for b in blocks)


def test_error_results_say_what_happened(impl):
    ex = FakeExecutor(fail_on={"key"})
    script = [[("key", {"text": "x"}), ("type", {"text": "hi"})], "ok"]
    _, fake, _ = run(impl, script, executor=ex)
    failed, skipped = fake.requests[1]["messages"][-1]["content"]
    assert "exploded" in str(failed["content"]), "the failed action's result should include the exception message"
    assert skipped["content"] == impl.loop.NOT_EXECUTED


def test_run_continues_after_a_failure(impl):
    ex = FakeExecutor(fail_on={"key"})
    result, fake, _ = run(impl, [[("key", {"text": "x"})], [("screenshot", {})], "ok"], executor=ex)
    assert result.status == "done", "a failed action is reported to Claude, not raised out of run_agent"
    assert len(fake.requests) == 3


def test_on_action_callback(impl):
    seen = []
    ex = FakeExecutor(fail_on={"key"})
    run(impl, [[("screenshot", {}), ("key", {"text": "x"}), ("type", {"text": "y"})], "ok"],
        executor=ex, on_action=lambda name, inp, res: seen.append((name, bool(res.get("is_error")))))
    assert seen == [("screenshot", False), ("key", True), ("type", True)], \
        "call on_action(name, input, tool_result) once per tool_use block, skipped ones included"
