"""Writing mermaid text to files: text, Markdown and HTML need nothing installed;
svg, png and pdf go through the mermaid CLI (Node)."""
from __future__ import annotations

import html
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from .node import installed

TEXT_FORMATS = (".mmd", ".md", ".html")
IMAGE_FORMATS = (".svg", ".png", ".pdf")
DEFAULT_TIMEOUT = 180.0
# The mermaid version the pinned CLI bundles, so HTML pages and images agree.
MERMAID_CDN = "https://cdn.jsdelivr.net/npm/mermaid@12.4.1/dist/mermaid.min.js"
PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  body {{ margin: 0; padding: 16px; font-family: system-ui, sans-serif; background: #fff; }}
  @media (prefers-color-scheme: dark) {{ body {{ background: #14110f; }} }}
  pre.mermaid {{ margin: 0; overflow-x: auto; }}
</style>
</head>
<body>
<pre class="mermaid">{mermaid}</pre>
<script src="{cdn}"></script>
<script>
  const dark = matchMedia("(prefers-color-scheme: dark)").matches;
  mermaid.initialize({{ startOnLoad: true, securityLevel: "strict", theme: dark ? "dark" : "default" }});
</script>
</body>
</html>
"""


def html_page(text: str, title: str = "Diagram") -> str:
    """A standalone page that draws the mermaid text in the browser with mermaid.js from a CDN."""
    return PAGE.format(title=html.escape(title), mermaid=html.escape(text.rstrip("\n")), cdn=MERMAID_CDN)


def mmdc() -> list[str]:
    """The command that runs the mermaid CLI: $MMDC, else the `mermaid-kit setup`
    install, else mmdc on PATH. The CLI is a requirement for image output, so a
    missing one raises RuntimeError."""
    if os.environ.get("MMDC"):
        return [os.environ["MMDC"]]
    command = installed() or ([shutil.which("mmdc")] if shutil.which("mmdc") else None)
    if not command:
        raise RuntimeError("mermaid CLI (mmdc) not found, and it is required for svg, png and pdf output: "
                           "run `mermaid-kit setup`, or set MMDC to an mmdc you installed")
    return command


def write(text: str, path: str | Path, background: str = "white", scale: int = 2,
          timeout: float | None = None) -> Path:
    """Write mermaid text to path; the format comes from the suffix.

    .mmd (the text), .md (a fenced block) and .html (a page that draws it) need
    nothing installed. .svg, .png and .pdf run the mermaid CLI, which raises
    RuntimeError if it fails or runs past timeout seconds (default
    $MERMAID_RENDER_TIMEOUT, else 180)."""
    path = Path(path)
    body = text.rstrip("\n")
    if path.suffix == ".mmd":
        path.write_text(body + "\n")
    elif path.suffix == ".md":
        path.write_text(f"```mermaid\n{body}\n```\n")
    elif path.suffix == ".html":
        path.write_text(html_page(body, path.stem))
    elif path.suffix in IMAGE_FORMATS:
        _render(body, path, background, scale, timeout)
    else:
        raise ValueError(f"can't save {path.name}, use one of {', '.join(TEXT_FORMATS + IMAGE_FORMATS)}")
    return path


def _render(text: str, path: Path, background: str, scale: int, timeout: float | None) -> None:
    limit = timeout if timeout is not None else float(os.environ.get("MERMAID_RENDER_TIMEOUT", DEFAULT_TIMEOUT))
    command = mmdc()
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp, "diagram.mmd")
        src.write_text(text + "\n")
        cmd = [*command, "-q", "-i", str(src), "-o", str(path), "-b", background, "-s", str(scale)]
        try:
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=limit)
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"mermaid CLI timed out after {limit:g}s") from None
    if done.returncode:
        raise RuntimeError(f"mermaid CLI failed: {done.stderr.strip() or done.stdout.strip()}")
