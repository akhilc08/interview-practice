"""Lesson 8: the whole agent, end to end, on a Retina-sized browser."""
from conftest import center, to_image
from harness.fake_claude import FakeClaude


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
