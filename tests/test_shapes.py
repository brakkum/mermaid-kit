"""One Node class per mermaid flowchart shape."""
import pytest

from mermaid_kit import (Asymmetric, Box, Circle, Cylinder, Diamond, DoubleCircle, Flowchart, Group,
                         Hexagon, Node, Parallelogram, ParallelogramAlt, Round, Stadium, Subroutine,
                         Trapezoid, TrapezoidAlt)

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


def test_every_shape_has_a_class():
    assert {shape for _, shape, _ in SHAPES} == set(Node.SHAPES)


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
