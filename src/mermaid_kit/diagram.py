"""What every diagram type shares: ids, text checks, and Markdown/HTML/file output."""
from __future__ import annotations

import re
from pathlib import Path

from .output import html_page, write


def _id(key: str) -> str:
    """A mermaid id from a key: every non-word character becomes `_`."""
    return re.sub(r"\W", "_", key)


def _text(value: str, what: str, forbid: str = "") -> str:
    """Free text that sits inside a statement. A `;` or a line break ends the
    statement early, and `forbid` names characters that close its delimiters."""
    bad = [c for c in ";\n" + forbid if c in value]
    if bad:
        raise ValueError(f"{what} can't contain {' or '.join(map(repr, bad))}: {value!r}")
    return value


def _pick(value: str, choices, what: str) -> str:
    if value not in choices:
        raise ValueError(f"unknown {what} {value!r}, pick one of {', '.join(choices)}")
    return value


class Diagram:
    """Base class: a subclass supplies render(), the mermaid text."""

    def render(self) -> str:
        raise NotImplementedError

    def markdown(self) -> str:
        return f"```mermaid\n{self.render()}\n```"

    def html(self, title: str = "Diagram") -> str:
        """A standalone page that draws the diagram in the browser with mermaid.js from a CDN."""
        return html_page(self.render(), title)

    def save(self, path: str | Path, background: str = "white", scale: int = 2,
             timeout: float | None = None) -> Path:
        """Write the diagram; the format comes from the suffix. See output.write."""
        return write(self.render(), path, background, scale, timeout)
