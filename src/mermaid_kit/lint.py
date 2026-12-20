"""Lint rules for mermaid text, and finding mermaid blocks in Markdown.

The builder enforces the same rules on every label, so these matter for
mermaid written by hand."""
from __future__ import annotations

import re

# GitHub's renderer reads a flowchart label opening with "1. ", "- " or "* " as a
# Markdown list and fails with "Unsupported markdown: list".
LIST_START = re.compile(r"\s*(\d+[.)]|[-*+])\s")
LIST_LABEL = re.compile(r'(\|"?|\["?|\("?|\{"?|label:\s*"?)\s*(\d+[.)]|[-*+])\s')
# Mermaid entities such as #quot; and #35; end in ';' but are not statement separators.
ENTITY = re.compile(r"#\w+;")


def lint(text: str) -> list[tuple[int, str]]:
    """Problems as (line number within text, message)."""
    flowchart = text.lstrip().startswith(("flowchart", "graph"))
    out = []
    for n, line in enumerate(text.split("\n"), 1):
        if ";" in ENTITY.sub("", line):
            out.append((n, f"';' is a statement separator in mermaid, use a comma: {line.strip()[:70]}"))
        if flowchart and LIST_LABEL.search(line):
            out.append((n, "a flowchart label starting like a Markdown list breaks on GitHub "
                           f"(Unsupported markdown: list), write '1 · x' not '1. x': {line.strip()[:70]}"))
    return out


def blocks(markdown: str) -> list[tuple[int, str]]:
    """Each mermaid block in a Markdown document, as (line number of its first line, text)."""
    found, cur, start = [], None, 0
    for i, line in enumerate(markdown.split("\n"), 1):
        s = line.strip()
        if cur is None and s.startswith("```mermaid"):
            cur, start = [], i + 1
        elif cur is not None and s.startswith("```"):
            found.append((start, "\n".join(cur) + "\n"))
            cur = None
        elif cur is not None:
            cur.append(line)
    return found
