"""The flowchart builder: Flowchart, Node, Group, Edge and Line."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .lint import LIST_START
from .output import html_page, write

SHAPES = {
    "box": '["{}"]', "round": '("{}")', "stadium": '(["{}"])', "subroutine": '[["{}"]]',
    "cylinder": '[("{}")]', "circle": '(("{}"))', "double_circle": '((("{}")))', "asymmetric": '>"{}"]',
    "diamond": '{{"{}"}}', "hexagon": '{{{{"{}"}}}}',
    "parallelogram": '[/"{}"/]', "parallelogram_alt": '[\\"{}"\\]',
    "trapezoid": '[/"{}"\\]', "trapezoid_alt": '[\\"{}"/]',
}
# The shapes mermaid 11.3 added, as kit name -> mermaid's short name, drawn as
# id@{ shape: <short name>, label: "..." }. Older renderers can't draw them.
EXPANDED = {
    "notched_rectangle": "notch-rect", "hourglass": "hourglass", "lightning_bolt": "bolt",
    "curly_brace": "brace", "curly_brace_right": "brace-r", "curly_braces": "braces",
    "half_rounded_rectangle": "delay", "horizontal_cylinder": "h-cyl", "lined_cylinder": "lin-cyl",
    "curved_trapezoid": "curv-trap", "divided_rectangle": "div-rect", "document": "doc",
    "triangle": "tri", "filled_rectangle": "fork", "window_pane": "win-pane", "filled_circle": "f-circ",
    "lined_document": "lin-doc", "lined_rectangle": "lin-rect", "notched_pentagon": "notch-pent",
    "flipped_triangle": "flip-tri", "sloped_rectangle": "sl-rect", "stacked_document": "docs",
    "stacked_rectangle": "st-rect", "flag": "flag", "small_circle": "sm-circ", "framed_circle": "fr-circ",
    "bow_tie_rectangle": "bow-rect", "crossed_circle": "cross-circ", "tagged_document": "tag-doc",
    "tagged_rectangle": "tag-rect", "text_block": "text",
}
SHAPES.update({name: "@{{ shape: " + short + ', label: "{}" }}' for name, short in EXPANDED.items()})
LINES = {"solid": "-->", "dotted": "-.->", "thick": "==>"}
DIRECTIONS = ("TD", "TB", "BT", "LR", "RL")


@dataclass(frozen=True)
class Line:
    """A reusable edge style: purple = Line("dotted", "#7c3aed", "3px"), then a.to(b, "x", purple)."""
    kind: str = "solid"
    color: str | None = None
    width: str | None = None

    def __post_init__(self) -> None:
        if self.kind not in LINES:
            raise ValueError(f"unknown line {self.kind!r}, pick one of {', '.join(LINES)}")


def _label(text: str) -> str:
    if ";" in text:
        raise ValueError(f"';' ends a mermaid statement, use a comma: {text!r}")
    if LIST_START.match(text):
        raise ValueError(f"GitHub reads this label as a Markdown list, write '1 · x' not '1. x': {text!r}")
    return text.replace('"', "#quot;")


def _id(key: str) -> str:
    return re.sub(r"\W", "_", key)


class Node:
    """A node of any shape. The shape classes below (Box, Cylinder, Diamond, ...) fix it."""
    SHAPES = SHAPES
    SHAPE = "box"

    def __init__(self, key: str, label: str | None = None, shape: str | None = None, cls: str | None = None):
        shape = shape or self.SHAPE
        if shape not in SHAPES:
            raise ValueError(f"unknown shape {shape!r}, pick one of {', '.join(SHAPES)}")
        self.id, self.label, self.shape, self.cls = _id(key), _label(key if label is None else label), shape, cls
        self.chart: Flowchart | None = None

    def to(self, other: Node, label: str | None = None, line: str | Line = "solid",
           color: str | None = None, width: str | None = None) -> Node:
        """Draw an arrow to other and return other, so calls chain along a path.
        line is a kind ("solid", "dotted", "thick") or a Line style; color and
        width, when given, override the Line's own."""
        if self.chart is None:
            raise ValueError(f"node {self.id!r} is not in a chart yet, add it before drawing from it")
        self.chart._edge(Edge(self, other, label, line, color, width))
        return other

    def dotted(self, other: Node, label: str | None = None,
               color: str | None = None, width: str | None = None) -> Node:
        return self.to(other, label, "dotted", color, width)

    def thick(self, other: Node, label: str | None = None,
              color: str | None = None, width: str | None = None) -> Node:
        return self.to(other, label, "thick", color, width)

    def render(self) -> str:
        """The node's line. An expanded shape leaves out :::cls, which mermaid rejects
        after @{...}; Flowchart.render gives it a `class id cls` line instead."""
        inline = self.cls and self.shape not in EXPANDED
        return self.id + SHAPES[self.shape].format(self.label) + (f":::{self.cls}" if inline else "")


class _Shape(Node):
    def __init__(self, key: str, label: str | None = None, cls: str | None = None):
        super().__init__(key, label, self.SHAPE, cls)


class Box(_Shape):
    """Rectangle: id["label"]."""
    SHAPE = "box"


class Round(_Shape):
    """Rounded rectangle: id("label")."""
    SHAPE = "round"


class Stadium(_Shape):
    """Pill: id(["label"])."""
    SHAPE = "stadium"


class Subroutine(_Shape):
    """Rectangle with double sides: id[["label"]]."""
    SHAPE = "subroutine"


class Cylinder(_Shape):
    """Database or topic: id[("label")]."""
    SHAPE = "cylinder"


class Circle(_Shape):
    """id(("label"))."""
    SHAPE = "circle"


class DoubleCircle(_Shape):
    """id((("label")))."""
    SHAPE = "double_circle"


class Asymmetric(_Shape):
    """Flag pointing left: id>"label"]."""
    SHAPE = "asymmetric"


class Diamond(_Shape):
    """Decision: id{"label"}."""
    SHAPE = "diamond"


class Hexagon(_Shape):
    """id{{"label"}}."""
    SHAPE = "hexagon"


class Parallelogram(_Shape):
    """Input or output, leaning right: id[/"label"/]."""
    SHAPE = "parallelogram"


class ParallelogramAlt(_Shape):
    """Leaning left: id[\\"label"\\]."""
    SHAPE = "parallelogram_alt"


class Trapezoid(_Shape):
    """Wide at the bottom: id[/"label"\\]."""
    SHAPE = "trapezoid"


class TrapezoidAlt(_Shape):
    """Wide at the top: id[\\"label"/]."""
    SHAPE = "trapezoid_alt"


# Shapes added in mermaid 11.3, drawn as id@{ shape: ..., label: "..." }.

class NotchedRectangle(_Shape):
    """Card (notch-rect)."""
    SHAPE = "notched_rectangle"


class Hourglass(_Shape):
    """Collate (hourglass)."""
    SHAPE = "hourglass"


class LightningBolt(_Shape):
    """Communication link (bolt)."""
    SHAPE = "lightning_bolt"


class CurlyBrace(_Shape):
    """Comment, brace on the left (brace)."""
    SHAPE = "curly_brace"


class CurlyBraceRight(_Shape):
    """Comment, brace on the right (brace-r)."""
    SHAPE = "curly_brace_right"


class CurlyBraces(_Shape):
    """Comment, braces on both sides (braces)."""
    SHAPE = "curly_braces"


class HalfRoundedRectangle(_Shape):
    """Delay (delay)."""
    SHAPE = "half_rounded_rectangle"


class HorizontalCylinder(_Shape):
    """Direct access storage (h-cyl)."""
    SHAPE = "horizontal_cylinder"


class LinedCylinder(_Shape):
    """Disk storage (lin-cyl)."""
    SHAPE = "lined_cylinder"


class CurvedTrapezoid(_Shape):
    """Display (curv-trap)."""
    SHAPE = "curved_trapezoid"


class DividedRectangle(_Shape):
    """Divided process (div-rect)."""
    SHAPE = "divided_rectangle"


class Document(_Shape):
    """Document (doc)."""
    SHAPE = "document"


class Triangle(_Shape):
    """Extract (tri)."""
    SHAPE = "triangle"


class FilledRectangle(_Shape):
    """Fork or join, a thick bar (fork)."""
    SHAPE = "filled_rectangle"


class WindowPane(_Shape):
    """Internal storage (win-pane)."""
    SHAPE = "window_pane"


class FilledCircle(_Shape):
    """Junction (f-circ)."""
    SHAPE = "filled_circle"


class LinedDocument(_Shape):
    """Lined document (lin-doc)."""
    SHAPE = "lined_document"


class LinedRectangle(_Shape):
    """Lined or shaded process (lin-rect)."""
    SHAPE = "lined_rectangle"


class NotchedPentagon(_Shape):
    """Loop limit (notch-pent)."""
    SHAPE = "notched_pentagon"


class FlippedTriangle(_Shape):
    """Manual file (flip-tri)."""
    SHAPE = "flipped_triangle"


class SlopedRectangle(_Shape):
    """Manual input (sl-rect)."""
    SHAPE = "sloped_rectangle"


class StackedDocument(_Shape):
    """Multiple documents (docs)."""
    SHAPE = "stacked_document"


class StackedRectangle(_Shape):
    """Multiple processes (st-rect)."""
    SHAPE = "stacked_rectangle"


class Flag(_Shape):
    """Paper tape (flag)."""
    SHAPE = "flag"


class SmallCircle(_Shape):
    """Start (sm-circ)."""
    SHAPE = "small_circle"


class FramedCircle(_Shape):
    """Stop (fr-circ)."""
    SHAPE = "framed_circle"


class BowTieRectangle(_Shape):
    """Stored data (bow-rect)."""
    SHAPE = "bow_tie_rectangle"


class CrossedCircle(_Shape):
    """Summary (cross-circ)."""
    SHAPE = "crossed_circle"


class TaggedDocument(_Shape):
    """Tagged document (tag-doc)."""
    SHAPE = "tagged_document"


class TaggedRectangle(_Shape):
    """Tagged process (tag-rect)."""
    SHAPE = "tagged_rectangle"


class TextBlock(_Shape):
    """Text with no border (text)."""
    SHAPE = "text_block"


class Edge:
    """An arrow from a to b, each a Node or a node key; drawn when added to a chart."""

    def __init__(self, a: Node | str, b: Node | str, label: str | None = None,
                 line: str | Line = "solid", color: str | None = None, width: str | None = None):
        style = line if isinstance(line, Line) else Line(line)
        self.a, self.b, self.label = a, b, _label(label) if label else None
        self.line = Line(style.kind, color or style.color, width or style.width)


class Group:
    """A subgraph holding nodes, groups and edges. Build it in one call,
    Group("Edge", Node("a"), Group("Inner", Node("b"))), or step by step,
    `with chart.group("Edge") as g: g.node(...); g.group("Inner")`."""

    def __init__(self, title: str, *items: Node | Group | Edge):
        self.title, self.items = _label(title), []
        self.id: str | None = None
        self.chart: Flowchart | None = None
        self.add(*items)

    def add(self, *items: Node | Group | Edge) -> None:
        if self.chart:
            self.chart._add(self.items, items)
        else:
            self.items.extend(items)

    def node(self, key: str, label: str | None = None, shape: str = "box", cls: str | None = None) -> Node:
        n = Node(key, label, shape, cls)
        self.add(n)
        return n

    def group(self, title: str) -> Group:
        g = Group(title)
        self.add(g)
        return g

    def __enter__(self) -> Group:
        return self

    def __exit__(self, *exc) -> None:
        return None


class Flowchart:
    def __init__(self, direction: str = "TD", *items: Node | Group | Edge, styles: dict[str, str] | None = None):
        if direction not in DIRECTIONS:
            raise ValueError(f"direction {direction!r} must come first, one of {', '.join(DIRECTIONS)}")
        self.direction = direction
        self.items: list = []
        self._ids: dict[str, Node] = {}
        self._groups = 0
        self._edges: list[str] = []
        self._link_styles: list[str] = []
        self._classes: dict[str, str] = dict(styles or {})
        self.add(*items)

    def add(self, *items: Node | Group | Edge) -> None:
        """Add nodes, groups (with everything inside them) and edges. Edges are drawn
        after the nodes of the same call, so they may name nodes that come later."""
        self._add(self.items, items)

    def node(self, key: str, label: str | None = None, shape: str = "box", cls: str | None = None) -> Node:
        n = Node(key, label, shape, cls)
        self.add(n)
        return n

    def group(self, title: str) -> Group:
        g = Group(title)
        self.add(g)
        return g

    def style(self, name: str, css: str) -> None:
        """Define a node class, used as node(..., cls=name)."""
        self._classes[name] = css

    def _add(self, into: list, items) -> None:
        edges: list[Edge] = []
        for it in items:
            self._register(it, edges)
        into.extend(items)
        for e in edges:
            self._edge(e)

    def _register(self, it, edges: list[Edge]) -> None:
        if isinstance(it, Edge):
            edges.append(it)
        elif isinstance(it, (Node, Group)):
            if it.chart is not None:
                raise ValueError(f"{type(it).__name__} {getattr(it, 'title', None) or it.id!r} is already in a chart")
            it.chart = self
            if isinstance(it, Node):
                if it.id in self._ids:
                    raise ValueError(f"node {it.id!r} already exists")
                self._ids[it.id] = it
            else:
                it.id, self._groups = f"g{self._groups}", self._groups + 1
                for child in it.items:
                    self._register(child, edges)
        else:
            raise TypeError(f"can't add {it!r}, expected a Node, Group or Edge")

    def _node(self, ref: Node | str) -> Node:
        if isinstance(ref, str):
            if _id(ref) not in self._ids:
                raise ValueError(f"no node with key {ref!r} in this chart")
            return self._ids[_id(ref)]
        if self._ids.get(ref.id) is not ref:
            raise ValueError(f"node {ref.id!r} belongs to another chart")
        return ref

    def _edge(self, e: Edge) -> None:
        a, b, kind, color = self._node(e.a), self._node(e.b), e.line.kind, e.line.color
        arrow = LINES[kind] + (f'|"{e.label}"|' if e.label else "")
        width = e.line.width or ("3px" if kind == "thick" and color else None)
        css = ",".join(([f"stroke:{color}"] if color else []) + ([f"stroke-width:{width}"] if width else []))
        if css:
            self._link_styles.append(f"linkStyle {len(self._edges)} {css}")
        self._edges.append(f"{a.id} {arrow} {b.id}")

    def render(self) -> str:
        out = [f"flowchart {self.direction}"]
        class_lines = []

        def walk(items: list, pad: str) -> None:
            for it in items:
                if isinstance(it, Group):
                    out.append(f'{pad}subgraph {it.id}["{it.title}"]')
                    walk(it.items, pad + "  ")
                    out.append(f"{pad}end")
                elif isinstance(it, Node):
                    out.append(pad + it.render())
                    if it.cls and it.shape in EXPANDED:
                        class_lines.append(f"class {it.id} {it.cls}")

        walk(self.items, "  ")
        out += [f"  {e}" for e in self._edges + self._link_styles + class_lines]
        out += [f"  classDef {k} {v}" for k, v in self._classes.items()]
        return "\n".join(out)

    def markdown(self) -> str:
        return f"```mermaid\n{self.render()}\n```"

    def html(self, title: str = "Diagram") -> str:
        """A standalone page that draws the chart in the browser with mermaid.js from a CDN."""
        return html_page(self.render(), title)

    def save(self, path: str | Path, background: str = "white", scale: int = 2,
             timeout: float | None = None) -> Path:
        """Write the chart; the format comes from the suffix. See output.write."""
        return write(self.render(), path, background, scale, timeout)
