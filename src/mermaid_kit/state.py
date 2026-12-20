"""State diagrams: states, the transitions between them, and states nested in states."""
from __future__ import annotations

from .diagram import Diagram, _id, _pick, _text

START = END = "[*]"  # the start or end of the diagram, or of the composite the transition is in
DIRECTIONS = ("TB", "BT", "LR", "RL")
SIDES = ("left", "right")


class State:
    """A state. Its key becomes the mermaid id; label is what shows."""

    def __init__(self, key: str, label: str | None = None, cls: str | None = None):
        self.id = _id(key)
        self.label = _text(key if label is None else label, "a state label", '"')
        self.cls = cls
        self.chart: StateDiagram | None = None
        self.parent: Composite | None = None

    def to(self, other: State | str, label: str | None = None) -> State | str:
        """A transition to other, or to END. It goes inside the composite both states
        share, else at the top level. Returns other, so calls chain along a path."""
        if self.chart is None:
            raise ValueError(f"state {self.id!r} is not in a diagram yet, add it before drawing from it")
        target = self.chart._state(other)
        shared = self.parent if target == END or getattr(target, "parent", None) is self.parent else None
        (shared or self.chart).add(Transition(self, target, label))
        return target

    def _head(self) -> str:
        return self.id if self.label == self.id else f'state "{self.label}" as {self.id}'


class Composite(State):
    """A state that holds states and transitions of its own: Composite("sending", State("a"), ...)."""

    def __init__(self, key: str, *items, label: str | None = None, cls: str | None = None):
        super().__init__(key, label, cls)
        self.items: list = list(items)

    def _head(self) -> str:
        return f"state {self.id}" if self.label == self.id else super()._head()

    def add(self, *items) -> None:
        if self.chart:
            self.chart._add(self, items)
        else:
            self.items.extend(items)

    def state(self, key: str, label: str | None = None, cls: str | None = None) -> State:
        s = State(key, label, cls)
        self.add(s)
        return s

    def composite(self, key: str, label: str | None = None) -> Composite:
        c = Composite(key, label=label)
        self.add(c)
        return c


class _Pseudo(State):
    MARK = ""

    def __init__(self, key: str):
        super().__init__(key)

    def _head(self) -> str:
        return f"state {self.id} <<{self.MARK}>>"


class Choice(_Pseudo):
    """A diamond where the path splits on a condition."""
    MARK = "choice"


class Fork(_Pseudo):
    """A bar where one path splits into parallel ones."""
    MARK = "fork"


class Join(_Pseudo):
    """A bar where parallel paths meet again."""
    MARK = "join"


class Transition:
    """An arrow from a to b; either may be START or END."""

    def __init__(self, a: State | str, b: State | str, label: str | None = None):
        self.a, self.b = a, b
        self.label = _text(label, "a transition label") if label else None


class Note:
    """A note left or right of a state."""

    def __init__(self, state: State | str, text: str, side: str = "right"):
        self.state, self.text, self.side = state, _text(text, "a note"), _pick(side, SIDES, "note side")


class StateDiagram(Diagram):
    def __init__(self, *items, direction: str | None = None, styles: dict[str, str] | None = None):
        self.direction = direction and _pick(direction, DIRECTIONS, "direction")
        self.items: list = []
        self._ids: dict[str, State] = {}
        self._classes: dict[str, str] = dict(styles or {})
        self.add(*items)

    def add(self, *items) -> None:
        """Add states, composites, transitions and notes, in order. Transitions may
        name states that come later in the same call."""
        self._add(self, items)

    def state(self, key: str, label: str | None = None, cls: str | None = None) -> State:
        s = State(key, label, cls)
        self.add(s)
        return s

    def composite(self, key: str, label: str | None = None) -> Composite:
        c = Composite(key, label=label)
        self.add(c)
        return c

    def style(self, name: str, css: str) -> None:
        """Define a state class, used as State(..., cls=name)."""
        self._classes[name] = css

    def _add(self, into, items) -> None:
        parent = into if isinstance(into, Composite) else None
        for it in items:
            if isinstance(it, State):
                self._register(it, parent)
        for it in items:
            self._check(it)
        into.items.extend(items)

    def _register(self, s: State, parent: Composite | None) -> None:
        if s.chart is not None:
            raise ValueError(f"state {s.id!r} is already in a diagram")
        if s.id in self._ids:
            raise ValueError(f"state {s.id!r} already exists")
        s.chart, s.parent, self._ids[s.id] = self, parent, s
        for child in getattr(s, "items", []):
            if isinstance(child, State):
                self._register(child, s)

    def _check(self, it) -> None:
        if isinstance(it, Transition):
            self._state(it.a), self._state(it.b)
        elif isinstance(it, Note):
            self._state(it.state)
        elif isinstance(it, Composite):
            for child in it.items:
                self._check(child)
        elif not isinstance(it, State):
            raise TypeError(f"can't add {it!r}, expected a state, composite, transition or note")

    def _state(self, ref: State | str) -> State | str:
        if ref == START:
            return ref
        if isinstance(ref, str):
            if _id(ref) not in self._ids:
                raise ValueError(f"no state with key {ref!r} in this diagram")
            return self._ids[_id(ref)]
        if self._ids.get(ref.id) is not ref:
            raise ValueError(f"state {ref.id!r} belongs to another diagram")
        return ref

    def _ref(self, ref: State | str) -> str:
        s = self._state(ref)
        return s if s == START else s.id

    def render(self) -> str:
        out = ["stateDiagram-v2"] + ([f"  direction {self.direction}"] if self.direction else [])
        class_lines: list[str] = []

        def walk(items: list, pad: str) -> None:
            for it in items:
                if isinstance(it, Composite):
                    out.append(f"{pad}{it._head()} {{")
                    walk(it.items, pad + "  ")
                    out.append(f"{pad}}}")
                elif isinstance(it, State):
                    out.append(pad + it._head())
                elif isinstance(it, Transition):
                    label = f": {it.label}" if it.label else ""
                    out.append(f"{pad}{self._ref(it.a)} --> {self._ref(it.b)}{label}")
                else:
                    out.append(f"{pad}note {it.side} of {self._ref(it.state)}: {it.text}")
                if isinstance(it, State) and it.cls:
                    class_lines.append(f"  class {it.id} {it.cls}")

        walk(self.items, "  ")
        out += [f"  classDef {k} {v}" for k, v in self._classes.items()]
        return "\n".join(out + class_lines)
