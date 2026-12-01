"""Level 3: the agent loop, against FakeClaude (which enforces the API's rules)."""
import base64
import io

import pytest
from PIL import Image

from conftest import center, to_image
from harness.fake_claude import FakeClaude


def _tiny_png_block():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "white").save(buf, format="PNG")
    return {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                        "data": base64.b64encode(buf.getvalue()).decode()}}


class FakeExecutor:
    def __init__(self, fail_on=()):
        self.calls = []
        self.fail_on = set(fail_on)

    def screenshot_block(self):
        return _tiny_png_block()

    def execute(self, name, tool_input):
        self.calls.append(name)
        if name in self.fail_on:
            raise RuntimeError(f"{name} exploded")
        if name in ("screenshot", "zoom"):
            return [self.screenshot_block()]
        return "OK"


def run(impl, script, executor=None, **kw):
    fake = FakeClaude(script)
    executor = executor or FakeExecutor()
    result = impl.loop.run_agent(fake, "Sign in as alice", executor, system="sys", **kw)
    return result, fake, executor


def test_first_message_is_task_then_screenshot(impl):
    _, fake, _ = run(impl, ["Nothing to do."])
    first = fake.requests[0]["messages"][0]
    assert first["role"] == "user"
    assert first["content"][0] == {"type": "text", "text": "Sign in as alice"}
    assert first["content"][1]["type"] == "image"


def test_text_only_answer_ends_the_run(impl):
    result, fake, ex = run(impl, ["All done."])
    assert result.status == "done"
    assert result.final_text == "All done."
    assert len(fake.requests) == 1 and ex.calls == []


def test_narration_before_actions_does_not_end_the_run(impl):
    result, fake, ex = run(impl, [[("left_click", {"coordinate": [1, 1]}), ("screenshot", {})], "Finished."])
    assert ex.calls == ["left_click", "screenshot"]
    assert result.status == "done" and result.final_text == "Finished."
    assert len(fake.requests) == 2


def test_results_go_back_in_one_user_message(impl):
    _, fake, _ = run(impl, [[("mouse_move", {"coordinate": [1, 1]}), ("screenshot", {})], "ok"])
    last = fake.requests[1]["messages"][-1]
    assert last["role"] == "user"
    assert [b["tool_use_id"] for b in last["content"]] == ["toolu_00_0", "toolu_00_1"]
    assert all(b["toolset_name"] == "computer" for b in last["content"])
    shot = last["content"][1]["content"]
    assert isinstance(shot, list) and shot[0]["type"] == "image"


def test_many_turns_keep_history_intact(impl):
    script = [[("screenshot", {})], [("key", {"text": "Tab"})], [("screenshot", {})], "done"]
    result, fake, _ = run(impl, script)
    assert result.status == "done"
    assert len(fake.requests) == 4
    assert len(result.messages) == 8


def test_failure_halts_the_rest_of_the_batch(impl):
    ex = FakeExecutor(fail_on={"key"})
    script = [[("left_click", {"coordinate": [1, 1]}), ("key", {"text": "x"}), ("type", {"text": "hi"})], "ok"]
    result, fake, _ = run(impl, script, executor=ex)
    assert ex.calls == ["left_click", "key"]
    blocks = fake.requests[1]["messages"][-1]["content"]
    assert [b.get("is_error", False) for b in blocks] == [False, True, True]
    assert "exploded" in str(blocks[1]["content"])
    assert blocks[2]["content"] == impl.loop.NOT_EXECUTED
    assert result.status == "done"


def test_stops_at_max_iterations(impl):
    result, fake, ex = run(impl, [[("screenshot", {})]] * 10, max_iterations=3)
    assert result.status == "max_iterations"
    assert len(fake.requests) == 3
    assert ex.calls == ["screenshot"] * 3


def test_refusal_stops(impl):
    result, _, ex = run(impl, [{"content": [], "stop_reason": "refusal"}])
    assert result.status == "refusal" and ex.calls == []


def test_on_action_callback(impl):
    seen = []
    run(impl, [[("screenshot", {})], "ok"], on_action=lambda name, inp, res: seen.append(name))
    assert seen == ["screenshot"]


def test_end_to_end_sign_in_and_add_todo(impl, make_browser):
    browser = make_browser(width=1440, height=900, dpr=2)
    executor = impl.actions.ComputerExecutor(browser)
    page = browser.page

    def click(selector):
        return lambda ctx: [("left_click", {"coordinate": to_image(center(page, selector), ctx.image_size, 1440)})]

    def click_and_type(selector, text):
        return lambda ctx: click(selector)(ctx) + [("type", {"text": text})]

    script = [
        click_and_type("#username", "alice"),
        click_and_type("#password", "hunter2"),
        lambda ctx: click("#signin")(ctx) + [("screenshot", {})],
        lambda ctx: click_and_type("#new-todo", "buy milk")(ctx) + [("key", {"text": "Return"}), ("screenshot", {})],
        "Signed in and added the todo.",
    ]
    fake = FakeClaude(script)
    result = impl.loop.run_agent(fake, "Sign in as alice and add 'buy milk'", executor, system="sys")
    assert result.status == "done"
    assert page.inner_text("#welcome") == "Hello, alice"
    assert page.locator("#todos li").all_inner_texts() == ["buy milk"]
