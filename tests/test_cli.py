"""The command line: `mermaid-kit check` and `mermaid-kit render`."""
from mermaid_kit.__main__ import main

GOOD = "flowchart TD\n  a --> b\n"


def test_check_passes_clean_files(tmp_path, capsys):
    (tmp_path / "a.mmd").write_text(GOOD)
    (tmp_path / "b.md").write_text(f"# B\n\n```mermaid\n{GOOD}```\n")
    assert main(["check", str(tmp_path / "a.mmd"), str(tmp_path / "b.md")]) == 0
    assert "2 diagrams checked, 0 problems" in capsys.readouterr().out


def test_check_reports_file_and_line(tmp_path, capsys):
    md = tmp_path / "doc.md"
    md.write_text('# Doc\n\n```mermaid\nflowchart TD\n  a["1. send"] --> b\n```\n')
    assert main(["check", str(md)]) == 1
    assert f"{md}:5:" in capsys.readouterr().out


def test_check_parse_uses_the_cli(tmp_path, capsys, fake_mmdc):
    (tmp_path / "bad.mmd").write_text("flowchart TD\n  BAD\n")
    assert main(["check", "--parse", str(tmp_path / "bad.mmd")]) == 1
    assert "Parse error on line 2" in capsys.readouterr().out


def test_check_parse_without_the_cli_stops_once(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("MMDC", raising=False)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))
    for n in ("a", "b"):
        (tmp_path / f"{n}.mmd").write_text(GOOD)
    assert main(["check", "--parse", str(tmp_path / "a.mmd"), str(tmp_path / "b.mmd")]) == 2
    err = capsys.readouterr().err
    assert err.count("not found") == 1


def test_render_writes_html_from_mmd(tmp_path):
    (tmp_path / "a.mmd").write_text(GOOD)
    assert main(["render", str(tmp_path / "a.mmd"), str(tmp_path / "a.html")]) == 0
    assert '<pre class="mermaid">flowchart TD' in (tmp_path / "a.html").read_text()


def test_render_takes_the_only_block_of_a_markdown_file(tmp_path, fake_mmdc):
    (tmp_path / "a.md").write_text(f"```mermaid\n{GOOD}```\n")
    assert main(["render", str(tmp_path / "a.md"), str(tmp_path / "a.svg")]) == 0
    assert (tmp_path / "a.svg").read_bytes().startswith(b"<svg")


def test_render_refuses_a_markdown_file_with_several_blocks(tmp_path, capsys):
    (tmp_path / "a.md").write_text(f"```mermaid\n{GOOD}```\n\n```mermaid\n{GOOD}```\n")
    assert main(["render", str(tmp_path / "a.md"), str(tmp_path / "a.html")]) == 2
    assert "2 mermaid blocks" in capsys.readouterr().err
