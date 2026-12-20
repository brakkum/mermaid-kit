#!/usr/bin/env python3
"""A stand-in for the mermaid CLI (mmdc), so tests need no Node or Chromium.

It accepts the arguments mermaid_kit passes and writes a minimal file of the
right type. Input containing BAD fails like a parse error; SLOW sleeps, to
exercise the timeout. With $FAKE_MMDC_NO_BROWSER set, every render fails the way
mmdc does when its browser was never downloaded.
"""
import os
import sys
import time
from pathlib import Path

args = sys.argv[1:]
if args == ["--version"]:
    print("12.2.0")
    sys.exit(0)
if os.environ.get("FAKE_MMDC_NO_BROWSER"):
    print("Error: Could not find Chrome (ver. 158.0.8127.88).", file=sys.stderr)
    sys.exit(1)
src = Path(args[args.index("-i") + 1])
out = Path(args[args.index("-o") + 1])
text = src.read_text()
if "BAD" in text:
    print("Error: Parse error on line 2", file=sys.stderr)
    sys.exit(1)
if "SLOW" in text:
    time.sleep(5)
body = {".svg": b"<svg xmlns='http://www.w3.org/2000/svg'></svg>",
        ".png": b"\x89PNG\r\n\x1a\nfake",
        ".pdf": b"%PDF-1.4 fake"}[out.suffix]
out.write_bytes(body)
