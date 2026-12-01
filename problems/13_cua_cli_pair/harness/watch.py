"""Watch an agent work: one scripted run in a visible browser, printing every step of the loop.

    uv run python -m harness.watch                 # your code (starter/)
    uv run python -m harness.watch --dpr 2         # pretend to be a Retina screen
    uv run python -m harness.watch --impl buggy    # Part 2's broken version

Claude is played by FakeClaude, so it's offline and free. The script signs in as
alice and adds a todo, the same task as tests/test_08_end_to_end.py. A red ring
on the page marks where each click actually landed.
"""
from __future__ import annotations

import argparse
import base64
import importlib
import json
import sys
import time
from pathlib import Path

from harness.fake_claude import FakeAPIError, FakeClaude, png_size

SITE = Path(__file__).resolve().parent / "site" / "index.html"
DIM, BOLD, RED, GREEN, CYAN, YELLOW, RESET = "\033[2m", "\033[1m", "\033[31m", "\033[32m", "\033[36m", "\033[33m", "\033[0m"


def describe_block(b: dict) -> str:
    kind = b.get("type")
    if kind == "text":
        return f'text "{b["text"][:70]}"'
    if kind == "image":
        try:
            w, h = png_size(base64.b64decode(b["source"]["data"]))
            return f"image {w}x{h}"
        except Exception:
            return "image (unreadable)"
    if kind == "thinking":
        return f"thinking (signature {b.get('signature')})"
    if kind == "tool_use":
        return f"tool_use {b['id']}: {b['name']} {json.dumps(b.get('input'))}"
    if kind == "tool_result":
        inner = b.get("content")
        inner = inner if isinstance(inner, str) else ", ".join(describe_block(x) for x in inner or [])
        err = f" {RED}is_error{RESET}" if b.get("is_error") else ""
        return f"tool_result {b.get('tool_use_id')}: {inner}{err}"
    return kind or "?"


class Narrator:
    """Wraps the client so every request and response is printed."""

    def __init__(self, client):
        self.client = client
        self.n = 0

    def create(self, *, system, messages, tools):
        self.n += 1
        print(f"\n{BOLD}== model call {self.n} {'=' * 50}{RESET}")
        print(f"{CYAN}OBSERVE{RESET}  sending {len(messages)} message(s). The newest one ({messages[-1]['role']}):")
        content = messages[-1]["content"]
        for b in content if isinstance(content, list) else [{"type": "text", "text": content}]:
            print(f"           - {describe_block(b)}")
        response = self.client.create(system=system, messages=messages, tools=tools)
        print(f"{YELLOW}PREDICT{RESET}  Claude replied (stop_reason={response['stop_reason']}):")
        for b in response["content"]:
            print(f"           - {describe_block(b)}")
        return response


def watch_browser(browser, delay):
    """Print each Browser call, in CSS pixels, so you can see what the coordinate mapping produced."""
    for name in ["move", "click", "drag", "scroll", "type_text", "press", "mouse_down", "mouse_up"]:
        original = getattr(browser, name)

        def wrapped(*args, _name=name, _original=original, **kw):
            shown = ", ".join([f"{a:.1f}" if isinstance(a, float) else repr(a) for a in args]
                              + [f"{k}={v!r}" for k, v in kw.items() if v not in ((), [], None)])
            print(f"           {DIM}browser.{_name}({shown}){RESET}")
            result = _original(*args, **kw)
            time.sleep(delay)
            return result

        setattr(browser, name, wrapped)


class NotOnPage(Exception):
    pass


def build_script(page, viewport_width):
    def css_center(selector):
        box = page.locator(selector).bounding_box()
        if box is None:
            raise NotOnPage(selector)
        return box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

    def step(fn):
        # If an earlier action misfired, the element may not be on the page; Claude would give up.
        def run(ctx):
            try:
                return fn(ctx)
            except NotOnPage as missing:
                return f"I can't see {missing} on the page, so an earlier action must have missed. Stopping."
        return run

    def click(selector):
        def at(ctx):
            # Where Claude would click: the element's center, in the pixels of the screenshot it saw.
            f = ctx.image_size[0] / viewport_width
            x, y = css_center(selector)
            return [("left_click", {"coordinate": [round(x * f), round(y * f)]})]
        return at

    def click_and_type(selector, text):
        return lambda ctx: click(selector)(ctx) + [("type", {"text": text})]

    return [
        step(click_and_type("#username", "alice")),
        step(click_and_type("#password", "hunter2")),
        step(lambda ctx: click("#signin")(ctx) + [("screenshot", {})]),
        step(lambda ctx: click_and_type("#new-todo", "buy milk")(ctx) + [("key", {"text": "Return"}), ("screenshot", {})]),
        "Signed in as alice and added 'buy milk'.",
    ]


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m harness.watch", description=__doc__.splitlines()[0])
    p.add_argument("--impl", default="starter")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--height", type=int, default=800)
    p.add_argument("--dpr", type=float, default=1.0)
    p.add_argument("--delay", type=float, default=0.6, help="seconds to pause after each browser action")
    p.add_argument("--headless", action="store_true")
    args = p.parse_args(argv)

    actions = importlib.import_module(f"{args.impl}.actions")
    browser_mod = importlib.import_module(f"{args.impl}.browser")
    loop = importlib.import_module(f"{args.impl}.loop")

    with browser_mod.Browser(args.width, args.height, args.dpr, headless=args.headless) as browser:
        browser.start(SITE.as_uri())
        executor = actions.ComputerExecutor(browser)
        print(f"{BOLD}viewport{RESET} {args.width}x{args.height} CSS px, dpr {args.dpr} "
              f"-> device screenshot {round(args.width * args.dpr)}x{round(args.height * args.dpr)} "
              f"-> Claude sees {executor.image_size[0]}x{executor.image_size[1]} (scale {executor.scale:.3f})")
        watch_browser(browser, args.delay)

        def on_action(name, tool_input, result):
            print(f"{GREEN}ACT{RESET}      ran {name}: {describe_block(result)}")

        client = Narrator(FakeClaude(build_script(browser.page, args.width)))
        try:
            result = loop.run_agent(client, "Sign in as alice (password hunter2) and add a todo 'buy milk'",
                                    executor, system="(system prompt)", on_action=on_action)
        except FakeAPIError as err:
            print(f"\n{RED}{BOLD}API rejected the request:{RESET} {RED}{err}{RESET}")
            print("This is the 400 the real API would return. The message says which rule was broken.")
            return 1
        except NotImplementedError as err:
            print(f"\n{YELLOW}Not written yet: {err or 'a stub'}.{RESET} "
                  "The viewer needs lessons 1-7 done (run the tests first).")
            return 1

        page = browser.page
        welcome = page.inner_text("#welcome") if page.is_visible("#welcome") else "(still on the login form)"
        todos = page.locator("#todos li").all_inner_texts()
        print(f"\n{BOLD}finished{RESET}: status={result.status}, {result.iterations} model call(s)")
        print(f"  final text: {result.final_text!r}")
        ok = welcome == "Hello, alice" and todos == ["buy milk"]
        print(f"  page shows: welcome={welcome!r}, todos={todos}  {GREEN + 'OK' if ok else RED + 'WRONG'}{RESET}")
        if not args.headless:
            input("\nPress Enter to close the browser...")
        return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
