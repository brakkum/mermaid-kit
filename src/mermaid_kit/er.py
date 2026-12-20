"""Entity relationship diagrams: entities with columns, and how many of each relate."""
from __future__ import annotations

import re

from .diagram import Diagram, _id, _pick, _text

# How many of an entity take part, as (marker beside a, marker beside b).
COUNTS = {"zero_or_one": ("|o", "o|"), "one": ("||", "||"),
          "zero_or_more": ("}o", "o{"), "one_or_more": ("}|", "|{")}
KEYS = ("PK", "FK", "UK")
DIRECTIONS = ("TB", "BT", "LR", "RL")
TYPE = re.compile(r"[A-Za-z_][\w\-\[\](),]*")
NAME = re.compile(r"\*?[A-Za-z_][\w\-\[\]]*")


class Column:
    """A column: Column("id", "uuid", "PK"), Column("email", "varchar(255)", "UK", comment="...")."""

    def __init__(self, name: str, type: str, *keys: str, comment: str | None = None):
        if not TYPE.fullmatch(type):
            raise ValueError(f"column type {type!r} must start with a letter and hold no spaces")
        if not NAME.fullmatch(name):
            raise ValueError(f"column name {name!r} must start with a letter and hold no spaces")
        self.name, self.type, self.keys = name, type, [_pick(k, KEYS, "key") for k in keys]
        self.comment = _text(comment, "a column comment", '"') if comment else None

    def render(self) -> str:
        keys = f" {', '.join(self.keys)}" if self.keys else ""
        return f"{self.type} {self.name}{keys}" + (f' "{self.comment}"' if self.comment else "")


class Entity:
    """A table or thing. Its key becomes the mermaid id; label is what shows."""

    def __init__(self, key: str, *columns: Column, label: str | None = None):
        if not all(isinstance(c, Column) for c in columns):
            raise TypeError("an Entity holds only columns, made with Column(name, type, ...)")
        self.id = _id(key)
        self.label = _text(key if label is None else label, "an entity label", '"')
        self.columns = list(columns)
        self.chart: ERDiagram | None = None

    def to(self, other: Entity | str, label: str = "", a_count: str = "one", b_count: str = "zero_or_more",
           identifying: bool = True) -> Entity:
        """A relationship to other; see Relationship. Returns other, so calls chain."""
        if self.chart is None:
            raise ValueError(f"entity {self.id!r} is not in a diagram yet, add it before relating it")
        self.chart.add(Relationship(self, other, label, a_count, b_count, identifying))
        return self.chart._entity(other)

    def render(self) -> list[str]:
        head = self.id if self.label == self.id else f'{self.id}["{self.label}"]'
        if not self.columns:
            return [head]
        return [f"{head} {{"] + [f"  {c.render()}" for c in self.columns] + ["}"]


class Relationship:
    """a relates to b. a_count is how many a's take part and b_count how many b's, each
    one of COUNTS; the default is one a to zero or more b's. identifying=False draws
    a dashed line, for a b that exists without its a."""

    def __init__(self, a: Entity | str, b: Entity | str, label: str = "", a_count: str = "one",
                 b_count: str = "zero_or_more", identifying: bool = True):
        self.a, self.b, self.label = a, b, _text(label, "a relationship label", '"')
        self.a_count, self.b_count = _pick(a_count, COUNTS, "count"), _pick(b_count, COUNTS, "count")
        self.identifying = identifying


class ERDiagram(Diagram):
    def __init__(self, *items, direction: str | None = None):
        self.direction = direction and _pick(direction, DIRECTIONS, "direction")
        self._entities: list[Entity] = []
        self._relationships: list[Relationship] = []
        self._ids: dict[str, Entity] = {}
        self.add(*items)

    def add(self, *items) -> None:
        """Add entities and relationships. Relationships may name entities that come
        later in the same call."""
        for it in items:
            if isinstance(it, Entity):
                if it.chart is not None:
                    raise ValueError(f"entity {it.id!r} is already in a diagram")
                if it.id in self._ids:
                    raise ValueError(f"entity {it.id!r} already exists")
                it.chart, self._ids[it.id] = self, it
                self._entities.append(it)
            elif not isinstance(it, Relationship):
                raise TypeError(f"can't add {it!r}, expected an Entity or Relationship")
        for it in items:
            if isinstance(it, Relationship):
                self._entity(it.a), self._entity(it.b)
                self._relationships.append(it)

    def entity(self, key: str, *columns: Column, label: str | None = None) -> Entity:
        e = Entity(key, *columns, label=label)
        self.add(e)
        return e

    def _entity(self, ref: Entity | str) -> Entity:
        if isinstance(ref, str):
            if _id(ref) not in self._ids:
                raise ValueError(f"no entity with key {ref!r} in this diagram")
            return self._ids[_id(ref)]
        if self._ids.get(ref.id) is not ref:
            raise ValueError(f"entity {ref.id!r} belongs to another diagram")
        return ref

    def render(self) -> str:
        out = ["erDiagram"] + ([f"  direction {self.direction}"] if self.direction else [])
        for e in self._entities:
            out += [f"  {line}" for line in e.render()]
        for r in self._relationships:
            a, b = self._entity(r.a).id, self._entity(r.b).id
            line = "--" if r.identifying else ".."
            out.append(f'  {a} {COUNTS[r.a_count][0]}{line}{COUNTS[r.b_count][1]} {b} : "{r.label}"')
        return "\n".join(out)
