"""Lesson 9: the system prompt and the cua command line."""
import json

import pytest
from PIL import Image

from harness.fake_claude import FakeClaude


def test_build_system_prompt_mentions_url_and_size(impl):
    prompt = impl.model.build_system_prompt("https://example.com", (1024, 768))
    assert "https://example.com" in prompt and "1024x768" in prompt


def test_runs_task_and_prints_summary(impl, site_url, capsys):
    fake = FakeClaude([[("screenshot", {})], "Finished the task."])
    code = impl.cli.main(["--url", site_url, "do the thing"], client=fake)
    out = capsys.readouterr().out
    assert code == 0
    assert "Finished the task." in out
    assert "screenshot" in out  # each action is printed as it runs


def test_exit_code_when_out_of_steps(impl, site_url):
    fake = FakeClaude([[("screenshot", {})]] * 10)
    assert impl.cli.main(["--url", site_url, "--max-steps", "2", "loop forever"], client=fake) == 2
    assert len(fake.requests) == 2


def test_viewport_flags(impl, site_url):
    fake = FakeClaude(["ok"])
    impl.cli.main(["--url", site_url, "--width", "1024", "--height", "768", "t"], client=fake)
    first_image = fake.requests[0]["messages"][0]["content"][1]
    import base64, io
    img = Image.open(io.BytesIO(base64.b64decode(first_image["source"]["data"])))
    assert img.size == (1024, 768)


def test_system_prompt_mentions_screenshot_size(impl, site_url):
    fake = FakeClaude(["ok"])
    impl.cli.main(["--url", site_url, "--width", "1024", "--height", "768", "t"], client=fake)
    assert "1024x768" in fake.requests[0]["system"]


def test_system_prompt_uses_the_size_claude_actually_sees(impl, site_url):
    import base64, io
    fake = FakeClaude(["ok"])
    impl.cli.main(["--url", site_url, "--dpr", "2", "t"], client=fake)
    first_image = fake.requests[0]["messages"][0]["content"][1]
    w, h = Image.open(io.BytesIO(base64.b64decode(first_image["source"]["data"]))).size
    assert f"{w}x{h}" in fake.requests[0]["system"], \
        f"screenshots are {w}x{h}, so the system prompt must say {w}x{h} (not the CSS viewport size)"


@pytest.mark.parametrize("argv", [
    ["--url", "ftp://example.com", "t"],
    ["--url", "file:///definitely/not/here.html", "t"],
    ["--url", "https://", "t"],
    ["--max-steps", "0", "t"],
    ["--width", "-5", "t"],
    [],
])
def test_bad_arguments_exit_2(impl, site_url, argv):
    if argv and argv[0] != "--url":
        argv = ["--url", site_url] + argv
    with pytest.raises(SystemExit) as exc:
        impl.cli.main(argv, client=FakeClaude(["ok"]))
    assert exc.value.code == 2


def test_api_error_exits_1(impl, site_url, capsys):
    class Broken:
        def create(self, **kw):
            raise RuntimeError("529 overloaded")

    assert impl.cli.main(["--url", site_url, "t"], client=Broken()) == 1
    assert "overloaded" in capsys.readouterr().err


def test_log_dir_saves_transcript_without_base64(impl, site_url, tmp_path):
    fake = FakeClaude([[("screenshot", {})], "ok"])
    impl.cli.main(["--url", site_url, "--log-dir", str(tmp_path), "t"], client=fake)
    text = (tmp_path / "transcript.json").read_text()
    messages = json.loads(text)
    assert messages[0]["role"] == "user"
    assert "iVBOR" not in text  # base64 PNG header
    assert len(list(tmp_path.glob("*.png"))) >= 2
