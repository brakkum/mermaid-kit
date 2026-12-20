"""mermaid-kit check FILE... [--parse]   lint .mmd files and the mermaid blocks of .md files
mermaid-kit render IN OUT [...]       write IN (.mmd, or a .md with one block) as OUT (.mmd/.md/.html/.svg/.png/.pdf)
mermaid-kit setup                     install Node (through nvm) and the pinned mermaid CLI that images need
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

from .lint import blocks, lint
from .node import SetupError, required_cli, setup
from .output import mmdc, write


def diagrams(path: Path) -> list[tuple[int, str]]:
    """(first line, text) of each diagram in a file: every block of a .md, else the whole file."""
    text = path.read_text(errors="replace")
    return blocks(text) if path.suffix == ".md" else [(1, text)]


def parse_error(text: str) -> str | None:
    """The mermaid CLI's error for text, or None if it parses."""
    with tempfile.TemporaryDirectory() as tmp:
        try:
            write(text, Path(tmp, "check.svg"))
        except RuntimeError as e:
            return str(e)
    return None


def check(files: list[Path], parse: bool) -> int:
    if parse:
        try:
            mmdc()
        except RuntimeError as e:
            print(e, file=sys.stderr)
            return 2
    n_diagrams = n_problems = 0
    for path in files:
        for start, text in diagrams(path):
            n_diagrams += 1
            problems = [(start + n - 1, msg) for n, msg in lint(text)]
            if parse and not problems and (err := parse_error(text)):
                problems = [(start, err)]
            for line, msg in problems:
                print(f"{path}:{line}: {msg}")
            n_problems += len(problems)
    print(f"{n_diagrams} diagrams checked, {n_problems} problems")
    return 1 if n_problems else 0


def render(src: Path, out: Path, background: str, scale: int) -> int:
    found = diagrams(src)
    if len(found) != 1:
        print(f"{src} has {len(found)} mermaid blocks, render needs exactly one", file=sys.stderr)
        return 2
    try:
        print(write(found[0][1], out, background, scale))
    except (ValueError, RuntimeError) as e:
        print(e, file=sys.stderr)
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="mermaid-kit", description="Lint and write mermaid diagrams.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="lint .mmd files and the mermaid blocks of .md files")
    c.add_argument("files", nargs="+", type=Path)
    c.add_argument("--parse", action="store_true", help="also parse each clean diagram with the mermaid CLI")
    r = sub.add_parser("render", help="write a diagram as .mmd, .md, .html, .svg, .png or .pdf")
    r.add_argument("src", type=Path)
    r.add_argument("out", type=Path)
    r.add_argument("--background", default="white")
    r.add_argument("--scale", type=int, default=2)
    sub.add_parser("setup", help="install Node (through nvm) and the pinned mermaid CLI that images need")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return check(a.files, a.parse)
    if a.cmd == "setup":
        return run_setup()
    return render(a.src, a.out, a.background, a.scale)


def run_setup() -> int:
    try:
        node, cli = setup()
    except SetupError as e:
        print(f"setup failed: {e}", file=sys.stderr)
        return 1
    print(f"mermaid CLI {required_cli()} ready: {node} {cli}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
