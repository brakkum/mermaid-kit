"""The README is the reference: every public name must be documented in it."""
import re
from pathlib import Path

import mermaid_kit
from mermaid_kit.kit import _Shape

README = (Path(__file__).parents[1] / "README.md").read_text()
REFERENCE = README[README.index("## Reference"):]


def test_every_public_name_has_a_reference_entry():
    missing = [n for n in mermaid_kit.__all__ if f"`{n}`" not in REFERENCE]
    assert missing == []


def test_every_shape_row_shows_its_real_syntax():
    for name in mermaid_kit.__all__:
        cls = getattr(mermaid_kit, name)
        if isinstance(cls, type) and issubclass(cls, _Shape):
            row = re.search(rf"^\| `{name}` \|.*$", REFERENCE, re.M)
            assert row, f"no shape row for {name}"
            syntax = cls("id", "label").render()
            if "@{" in syntax:
                syntax = syntax.split(", label")[0] + " }"  # rows show id@{ shape: x }
            assert f"`{syntax}`" in row.group(0), f"{name}: expected `{syntax}` in {row.group(0)}"
