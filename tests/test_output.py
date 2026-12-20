"""Writing charts and raw mermaid text: text formats need nothing, images go through the CLI."""
import pytest

from mermaid_kit import Flowchart, html_page, mmdc, write


def chart():
    d = Flowchart()
    d.node("a", "x < y").to(d.node("b"), "go")
    return d


def test_html_is_a_page_that_draws_the_chart():
    page = chart().html(title="A & B")
    assert page.startswith("<!DOCTYPE html>")
    assert "<title>A &amp; B</title>" in page
    assert '<pre class="mermaid">flowchart TD\n  a[&quot;x &lt; y&quot;]' in page
    assert "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js" in page


def test_text_formats_never_call_the_cli(tmp_path, monkeypatch):
    monkeypatch.setenv("MMDC", "/nonexistent/mmdc")
    d = chart()
    assert d.save(tmp_path / "d.mmd").read_text() == d.render() + "\n"
    assert d.save(tmp_path / "d.md").read_text() == d.markdown() + "\n"
    assert d.save(tmp_path / "d.html").read_text() == d.html(title="d")


def test_write_takes_raw_mermaid_text(tmp_path):
    text = "sequenceDiagram\n  A->>B: hi\n"
    assert write(text, tmp_path / "s.md").read_text() == "```mermaid\nsequenceDiagram\n  A->>B: hi\n```\n"
    assert html_page(text, "s") == write(text, tmp_path / "s.html").read_text()


@pytest.mark.parametrize("suffix, magic", [(".svg", b"<svg"), (".png", b"\x89PNG"), (".pdf", b"%PDF")])
def test_images_go_through_the_cli(tmp_path, fake_mmdc, suffix, magic):
    out = chart().save(tmp_path / f"d{suffix}")
    assert out.read_bytes().startswith(magic)


def test_cli_failure_is_a_readable_error(tmp_path, fake_mmdc):
    with pytest.raises(RuntimeError, match="Parse error on line 2"):
        write("flowchart TD\n  BAD\n", tmp_path / "d.svg")


def test_slow_render_times_out(tmp_path, fake_mmdc):
    with pytest.raises(RuntimeError, match="timed out after 0.5s"):
        write("flowchart TD\n  SLOW\n", tmp_path / "d.svg", timeout=0.5)


def test_timeout_comes_from_the_environment(tmp_path, fake_mmdc, monkeypatch):
    monkeypatch.setenv("MERMAID_RENDER_TIMEOUT", "0.5")
    with pytest.raises(RuntimeError, match="timed out after 0.5s"):
        write("flowchart TD\n  SLOW\n", tmp_path / "d.svg")


def test_rejects_unknown_format(tmp_path):
    with pytest.raises(ValueError, match="can't save d.gif"):
        chart().save(tmp_path / "d.gif")


def test_mmdc_lookup_order(tmp_path, monkeypatch):
    monkeypatch.setenv("MMDC", "/opt/x/mmdc")
    assert mmdc() == ["/opt/x/mmdc"]
    monkeypatch.delenv("MMDC")
    on_path = tmp_path / "mmdc"
    on_path.write_text("#!/bin/sh\n")
    on_path.chmod(0o755)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert mmdc() == [str(on_path)]
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    with pytest.raises(RuntimeError, match="npm install -g @mermaid-js/mermaid-cli"):
        mmdc()  # required, so no npx fallback


def test_images_without_the_cli_fail_clearly(tmp_path, monkeypatch):
    monkeypatch.delenv("MMDC", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    with pytest.raises(RuntimeError, match="mermaid CLI .mmdc. not found"):
        chart().save(tmp_path / "d.svg")
    assert chart().save(tmp_path / "d.html").exists()  # text formats still work
