"""One Node class per mermaid flowchart shape."""
import pytest

import mermaid_kit
from mermaid_kit import (Asymmetric, Box, Circle, Cylinder, Diamond, DoubleCircle, Document, Flowchart,
                         Group, Hexagon, Node, Parallelogram, ParallelogramAlt, Round, Stadium, Subroutine,
                         Trapezoid, TrapezoidAlt, lint)

# The shapes mermaid 11.3 added, drawn with id@{ shape: <name>, label: "..." }.
EXPANDED = [
    ("NotchedRectangle", "notched_rectangle", "notch-rect"),
    ("Hourglass", "hourglass", "hourglass"),
    ("LightningBolt", "lightning_bolt", "bolt"),
    ("CurlyBrace", "curly_brace", "brace"),
    ("CurlyBraceRight", "curly_brace_right", "brace-r"),
    ("CurlyBraces", "curly_braces", "braces"),
    ("HalfRoundedRectangle", "half_rounded_rectangle", "delay"),
    ("HorizontalCylinder", "horizontal_cylinder", "h-cyl"),
    ("LinedCylinder", "lined_cylinder", "lin-cyl"),
    ("CurvedTrapezoid", "curved_trapezoid", "curv-trap"),
    ("DividedRectangle", "divided_rectangle", "div-rect"),
    ("Document", "document", "doc"),
    ("Triangle", "triangle", "tri"),
    ("FilledRectangle", "filled_rectangle", "fork"),
    ("WindowPane", "window_pane", "win-pane"),
    ("FilledCircle", "filled_circle", "f-circ"),
    ("LinedDocument", "lined_document", "lin-doc"),
    ("LinedRectangle", "lined_rectangle", "lin-rect"),
    ("NotchedPentagon", "notched_pentagon", "notch-pent"),
    ("FlippedTriangle", "flipped_triangle", "flip-tri"),
    ("SlopedRectangle", "sloped_rectangle", "sl-rect"),
    ("StackedDocument", "stacked_document", "docs"),
    ("StackedRectangle", "stacked_rectangle", "st-rect"),
    ("Flag", "flag", "flag"),
    ("SmallCircle", "small_circle", "sm-circ"),
    ("FramedCircle", "framed_circle", "fr-circ"),
    ("BowTieRectangle", "bow_tie_rectangle", "bow-rect"),
    ("CrossedCircle", "crossed_circle", "cross-circ"),
    ("TaggedDocument", "tagged_document", "tag-doc"),
    ("TaggedRectangle", "tagged_rectangle", "tag-rect"),
    ("TextBlock", "text_block", "text"),
]

SHAPES = [
    (Box, "box", 'a["A"]'),
    (Round, "round", 'a("A")'),
    (Stadium, "stadium", 'a(["A"])'),
    (Subroutine, "subroutine", 'a[["A"]]'),
    (Cylinder, "cylinder", 'a[("A")]'),
    (Circle, "circle", 'a(("A"))'),
    (DoubleCircle, "double_circle", 'a((("A")))'),
    (Asymmetric, "asymmetric", 'a>"A"]'),
    (Diamond, "diamond", 'a{"A"}'),
    (Hexagon, "hexagon", 'a{{"A"}}'),
    (Parallelogram, "parallelogram", 'a[/"A"/]'),
    (ParallelogramAlt, "parallelogram_alt", 'a[\\"A"\\]'),
    (Trapezoid, "trapezoid", 'a[/"A"\\]'),
    (TrapezoidAlt, "trapezoid_alt", 'a[\\"A"/]'),
]


@pytest.mark.parametrize("cls, shape, rendered", SHAPES)
def test_each_shape_class_renders_its_syntax(cls, shape, rendered):
    n = cls("a", "A")
    assert isinstance(n, Node)
    assert n.render() == rendered
    assert Node("a", "A", shape=shape).render() == rendered  # same as naming the shape


@pytest.mark.parametrize("name, shape, mermaid", EXPANDED)
def test_each_expanded_shape_class_renders_the_at_syntax(name, shape, mermaid):
    cls = getattr(mermaid_kit, name)
    expected = f'a@{{ shape: {mermaid}, label: "A" }}'
    assert cls("a", "A").render() == expected
    assert Node("a", "A", shape=shape).render() == expected
    assert name in mermaid_kit.__all__


def test_every_shape_has_a_class():
    names = {shape for _, shape, _ in SHAPES} | {shape for _, shape, _ in EXPANDED}
    assert names == set(Node.SHAPES)
    assert len(names) == 45


def test_expanded_shapes_take_their_class_as_a_statement():
    # mermaid rejects id@{ ... }:::cls, so the class goes on its own line
    d = Flowchart("LR", Document("spec", "Spec", cls="doc"), Box("svc", cls="svc"), styles={"doc": "fill:#eee"})
    out = d.render()
    assert '  spec@{ shape: doc, label: "Spec" }\n' in out
    assert '  svc["svc"]:::svc' in out
    assert "  class spec doc\n  classDef doc fill:#eee" in out


def test_escaped_quotes_pass_lint():
    d = Flowchart()
    d.add(Box("a", 'say "hi"'), Document("b", 'the "spec"'))
    assert lint(d.render()) == []


def test_shape_classes_take_a_class_and_work_in_charts():
    d = Flowchart("LR",
                  Group("Data", Cylinder("db", "Orders", cls="store")),
                  Diamond("ok", "Valid?"),
                  styles={"store": "fill:#fff1e8"})
    d.node("svc").to(d._node("ok")).to(d._node("db"), "yes")
    out = d.render()
    assert '    db[("Orders")]:::store' in out
    assert '  ok{"Valid?"}' in out
    assert '  ok -->|"yes"| db' in out


def test_label_defaults_to_key():
    assert Hexagon("svc").render() == 'svc{{"svc"}}'
