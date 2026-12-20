"""Architecture diagrams (mermaid's architecture-beta): services and junctions in
groups, joined by edges that leave and enter a chosen side of each."""
from __future__ import annotations

import re

from .diagram import Diagram, _id, _pick, _text

# Built into mermaid. Other names, such as "logos:aws-lambda", need that icon pack
# registered in the renderer, or they draw as a placeholder.
ICONS = ("cloud", "database", "disk", "internet", "server")
ICON = re.compile(r"[\w-]+(:[\w-]+)?")
SIDES = "LRTB"
ARROWS = {"none": ("-", "-"), "to": ("-", "->"), "from": ("<-", "-"), "both": ("<-", "->")}


def _icon(icon: str) -> str:
    if not ICON.fullmatch(icon):
        raise ValueError(f"icon {icon!r} must be a name such as 'server' or 'pack:name'")
    return icon


class _Point:
    KIND = ""

    def __init__(self, key: str):
        self.id = _id(key)
        self.chart: Architecture | None = None
        self.parent: Group | None = None

    def to(self, other: _Point | str, sides: str = "RL", label: str | None = None, arrow: str = "to",
           a_group: bool = False, b_group: bool = False) -> _Point:
        """An edge to other; see Edge. Returns other, so calls chain along a path."""
        if self.chart is None:
            raise ValueError(f"{self.KIND} {self.id!r} is not in a diagram yet, add it before drawing from it")
        self.chart.add(Edge(self, other, sides, label, arrow, a_group, b_group))
        return self.chart._point(other)

    def render(self) -> str:
        return f"junction {self.id}"


class Service(_Point):
    """A box with an icon. icon is one of ICONS, or pack:name from a registered icon pack."""
    KIND = "service"

    def __init__(self, key: str, label: str | None = None, icon: str = "server"):
        super().__init__(key)
        self.label = _text(key if label is None else label, "a service label", "[]")
        self.icon = _icon(icon)

    def render(self) -> str:
        return f"service {self.id}({self.icon})[{self.label}]"


class Junction(_Point):
    """A point where edges meet and split, drawn as a dot."""
    KIND = "junction"


class Group:
    """A labelled boundary around services, junctions and groups. Build it in one call,
    Group("Orders", Service("api"), ...), or step by step with `with d.group("Orders") as g:`."""

    def __init__(self, title: str, *items, icon: str = "cloud"):
        self.title, self.icon, self.items = _text(title, "a group title", "[]"), _icon(icon), []
        self.id: str | None = None
        self.chart: Architecture | None = None
        self.parent: Group | None = None
        self.add(*items)

    def add(self, *items) -> None:
        if self.chart:
            self.chart._add(self, items)
        else:
            self.items.extend(items)

    def service(self, key: str, label: str | None = None, icon: str = "server") -> Service:
        s = Service(key, label, icon)
        self.add(s)
        return s

    def junction(self, key: str) -> Junction:
        j = Junction(key)
        self.add(j)
        return j

    def group(self, title: str, icon: str = "cloud") -> Group:
        g = Group(title, icon=icon)
        self.add(g)
        return g

    def render(self) -> str:
        return f"group {self.id}({self.icon})[{self.title}]"

    def __enter__(self) -> Group:
        return self

    def __exit__(self, *exc) -> None:
        return None


class Edge:
    """A line from a to b. sides is two letters from L, R, T, B: the side it leaves a
    from, then the side it enters b on. arrow is "to" (head at b), "from", "both" or
    "none". a_group draws it from the edge of a's group rather than from a; b_group
    likewise. Mermaid allows one edge per direction between two points."""

    def __init__(self, a: _Point | str, b: _Point | str, sides: str = "RL", label: str | None = None,
                 arrow: str = "to", a_group: bool = False, b_group: bool = False):
        if len(sides) != 2 or any(s not in SIDES for s in sides):
            raise ValueError(f"sides is two letters from L, R, T, B, a's side then b's, such as 'RL': {sides!r}")
        self.a, self.b, self.sides = a, b, sides
        self.label = _text(label, "an edge label", "[]") if label else None
        self.arrow, self.a_group, self.b_group = _pick(arrow, ARROWS, "arrow"), a_group, b_group


class Architecture(Diagram):
    def __init__(self, *items):
        self.items: list = []
        self._ids: dict[str, _Point] = {}
        self._groups = 0
        self._edges: list[Edge] = []
        self._pairs: set[tuple[str, str]] = set()
        self.add(*items)

    def add(self, *items) -> None:
        """Add services, junctions, groups (with everything inside them) and edges.
        Edges may name points that come later in the same call."""
        self._add(None, items)

    def service(self, key: str, label: str | None = None, icon: str = "server") -> Service:
        s = Service(key, label, icon)
        self.add(s)
        return s

    def junction(self, key: str) -> Junction:
        j = Junction(key)
        self.add(j)
        return j

    def group(self, title: str, icon: str = "cloud") -> Group:
        g = Group(title, icon=icon)
        self.add(g)
        return g

    def _add(self, group: Group | None, items) -> None:
        edges: list[Edge] = []
        for it in items:
            self._register(it, group, edges)
        (group.items if group else self.items).extend(it for it in items if not isinstance(it, Edge))
        for e in edges:
            self._edge(e)

    def _register(self, it, parent: Group | None, edges: list[Edge]) -> None:
        if isinstance(it, Edge):
            edges.append(it)
            return
        if not isinstance(it, (_Point, Group)):
            raise TypeError(f"can't add {it!r}, expected a Service, Junction, Group or Edge")
        if it.chart is not None:
            raise ValueError(f"{getattr(it, 'title', None) or it.id!r} is already in a diagram")
        it.chart, it.parent = self, parent
        if isinstance(it, Group):
            it.id, self._groups = f"g{self._groups}", self._groups + 1
            for child in it.items:
                self._register(child, it, edges)
            it.items = [c for c in it.items if not isinstance(c, Edge)]
        else:
            if it.id in self._ids:
                raise ValueError(f"{it.id!r} already exists")
            self._ids[it.id] = it

    def _point(self, ref: _Point | str) -> _Point:
        if isinstance(ref, str):
            if _id(ref) not in self._ids:
                raise ValueError(f"no service or junction with key {ref!r} in this diagram")
            return self._ids[_id(ref)]
        if self._ids.get(ref.id) is not ref:
            raise ValueError(f"{ref.KIND} {ref.id!r} belongs to another diagram")
        return ref

    def _edge(self, e: Edge) -> None:
        a, b = self._point(e.a), self._point(e.b)
        for point, flag in ((a, e.a_group), (b, e.b_group)):
            if flag and point.parent is None:
                raise ValueError(f"{point.id!r} is not in a group, so the edge can't start at its group")
        if (a.id, b.id) in self._pairs:
            raise ValueError(f"there is already an edge from {a.id!r} to {b.id!r}, and mermaid allows one")
        self._pairs.add((a.id, b.id))
        self._edges.append(e)

    def render(self) -> str:
        out = ["architecture-beta"]

        def walk(items: list, group: Group | None) -> None:
            for it in items:
                out.append(f"  {it.render()}" + (f" in {group.id}" if group else ""))
                if isinstance(it, Group):
                    walk(it.items, it)

        walk(self.items, None)
        for e in self._edges:
            a, b = self._point(e.a), self._point(e.b)
            left, right = ARROWS[e.arrow]
            middle = f"[{e.label}]" if e.label else ""
            out.append(f"  {a.id}{'{group}' if e.a_group else ''}:{e.sides[0]} {left}{middle}{right} "
                       f"{e.sides[1]}:{b.id}{'{group}' if e.b_group else ''}")
        return "\n".join(out)
