"""Build mermaid diagrams from Python objects, lint mermaid text, and write it as
text, Markdown, HTML (no install needed) or svg/png/pdf (through the mermaid CLI).

Flowcharts are importable from here. The other diagram types each have a module:
mermaid_kit.sequence, mermaid_kit.state, mermaid_kit.er and mermaid_kit.architecture."""
from .kit import (Asymmetric, BowTieRectangle, Box, Circle, CrossedCircle, CurlyBrace, CurlyBraceRight,
                  CurlyBraces, CurvedTrapezoid, Cylinder, Diamond, DividedRectangle, Document, DoubleCircle,
                  Edge, FilledCircle, FilledRectangle, Flag, FlippedTriangle, Flowchart, FramedCircle, Group,
                  HalfRoundedRectangle, Hexagon, HorizontalCylinder, Hourglass, LightningBolt, Line,
                  LinedCylinder, LinedDocument, LinedRectangle, Node, NotchedPentagon, NotchedRectangle,
                  Parallelogram, ParallelogramAlt, Round, SlopedRectangle, SmallCircle, StackedDocument,
                  StackedRectangle, Stadium, Subroutine, TaggedDocument, TaggedRectangle, TextBlock,
                  Trapezoid, TrapezoidAlt, Triangle, WindowPane)
from .lint import blocks, lint
from .output import html_page, mmdc, write

__all__ = [
    "Edge", "Flowchart", "Group", "Line", "Node",
    # classic shapes
    "Box", "Round", "Stadium", "Subroutine", "Cylinder", "Circle", "DoubleCircle", "Asymmetric",
    "Diamond", "Hexagon", "Parallelogram", "ParallelogramAlt", "Trapezoid", "TrapezoidAlt",
    # shapes added in mermaid 11.3
    "NotchedRectangle", "Hourglass", "LightningBolt", "CurlyBrace", "CurlyBraceRight", "CurlyBraces",
    "HalfRoundedRectangle", "HorizontalCylinder", "LinedCylinder", "CurvedTrapezoid", "DividedRectangle",
    "Document", "Triangle", "FilledRectangle", "WindowPane", "FilledCircle", "LinedDocument",
    "LinedRectangle", "NotchedPentagon", "FlippedTriangle", "SlopedRectangle", "StackedDocument",
    "StackedRectangle", "Flag", "SmallCircle", "FramedCircle", "BowTieRectangle", "CrossedCircle",
    "TaggedDocument", "TaggedRectangle", "TextBlock",
    "blocks", "lint", "html_page", "mmdc", "write",
]
