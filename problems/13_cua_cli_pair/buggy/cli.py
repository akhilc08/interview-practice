"""cua: run a Claude computer-use agent against a website."""
from __future__ import annotations

import argparse
import base64
import copy
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

from .actions import ComputerExecutor
from .browser import Browser
from .loop import run_agent
from .model import AnthropicModel, build_system_prompt

EXIT_CODES = {"done": 0, "max_iterations": 2, "refusal": 3, "max_tokens": 3}


def _url(value: str) -> str:
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https", "file"):
        raise argparse.ArgumentTypeError(f"unsupported URL scheme: {value!r}")
    if parsed.scheme == "file" and not Path(parsed.path).exists():
        raise argparse.ArgumentTypeError(f"no such file: {parsed.path}")
    if parsed.scheme != "file" and not parsed.netloc:
        raise argparse.ArgumentTypeError(f"URL has no host: {value!r}")
    return value


def _positive_int(value: str) -> int:
    try:
        n = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not an integer: {value!r}") from None
    if n < 1:
        raise argparse.ArgumentTypeError(f"must be >= 1, got {n}")
    return n


def _dpr(value: str) -> float:
    try:
        d = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"not a number: {value!r}") from None
    if not 0.5 <= d <= 4:
        raise argparse.ArgumentTypeError("--dpr must be between 0.5 and 4")
    return d


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cua", description=__doc__)
    p.add_argument("task", help="what the agent should do")
    p.add_argument("--url", required=True, type=_url, help="page to open (http, https or file)")
    p.add_argument("--max-steps", type=_positive_int, default=25, help="max model calls")
    p.add_argument("--width", type=_positive_int, default=1280)
    p.add_argument("--height", type=_positive_int, default=800)
    p.add_argument("--dpr", type=_dpr, default=1.0, help="device pixel ratio (2 = Retina)")
    p.add_argument("--headed", action="store_true", help="show the browser window")
    p.add_argument("--model", default="claude-opus-5-5")
    p.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"])
    p.add_argument("--log-dir", type=Path, help="save transcript.json and screenshots here")
    return p


def save_run(log_dir: Path, messages: list) -> None:
    log_dir.mkdir(parents=True, exist_ok=True)
    messages = copy.deepcopy(messages)
    count = 0

    def walk(node):
        nonlocal count
        if isinstance(node, dict):
            if node.get("type") == "image" and node.get("source", {}).get("type") == "base64":
                count += 1
                name = f"image_{count:03d}.png"
                (log_dir / name).write_bytes(base64.b64decode(node["source"]["data"]))
                node["source"]["data"] = f"<saved {name}>"
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(messages)
    (log_dir / "transcript.json").write_text(json.dumps(messages, indent=2))


def main(argv: list[str] | None = None, client=None) -> int:
    args = build_parser().parse_args(argv)
    if client is None:
        try:
            client = AnthropicModel(model=args.model, effort=args.effort)
        except Exception as err:
            print(f"error: could not create the API client: {err}", file=sys.stderr)
            return 1

    step = 0

    def on_action(name, tool_input, result):
        nonlocal step
        step += 1
        flag = "  !! " + str(result["content"]) if result.get("is_error") else ""
        print(f"[{step}] {name} {json.dumps(tool_input)}{flag}", flush=True)

    with Browser(args.width, args.height, args.dpr, headless=not args.headed) as browser:
        browser.start(args.url)
        executor = ComputerExecutor(browser)
        system = build_system_prompt(args.url, executor.image_size)
        try:
            result = run_agent(client, args.task, executor, system=system,
                               max_iterations=args.max_steps, on_action=on_action)
        except Exception as err:
            print(f"error: {err}", file=sys.stderr)
            return 1

    if args.log_dir:
        save_run(args.log_dir, result.messages)
    if result.status == "done":
        print(result.final_text)
    else:
        print(f"stopped: {result.status} after {result.iterations} model call(s)", file=sys.stderr)
    return EXIT_CODES[result.status]
