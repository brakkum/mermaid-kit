"""Sequence diagrams: participants and the messages between them, in order."""
from __future__ import annotations

import re

from .diagram import Diagram, _id, _pick, _text

ARROWS = {"call": "->>", "reply": "-->>", "async": "-)", "async_reply": "--)",
          "lost": "-x", "lost_reply": "--x", "line": "->", "dotted_line": "-->"}
SIDES = ("over", "left", "right")
RGB = re.compile(r"rgba?\([\d\s.,%]+\)")
COLOR = re.compile(r"[A-Za-z]+|" + RGB.pattern)


class Participant:
    """A lifeline drawn as a box. Its key becomes the mermaid id; label is what shows."""
    KIND = "participant"

    def __init__(self, key: str, label: str | None = None):
        self.id = _id(key)
        self.label = _text(key if label is None else label, "a participant label")
        self.chart: Sequence | None = None

    def call(self, other: Participant | str, text: str, activate: bool = False,
             deactivate: bool = False) -> Participant:
        """A solid arrow to other. Returns other, so calls chain along a path."""
        return self._say(other, text, "call", activate, deactivate)

    def reply(self, other: Participant | str, text: str, activate: bool = False,
              deactivate: bool = False) -> Participant:
        """A dotted arrow back to other."""
        return self._say(other, text, "reply", activate, deactivate)

    def send(self, other: Participant | str, text: str, activate: bool = False,
             deactivate: bool = False) -> Participant:
        """An async message: an open arrowhead, nothing waits for it."""
        return self._say(other, text, "async", activate, deactivate)

    def _say(self, other, text, arrow, activate, deactivate) -> Participant:
        if self.chart is None:
            raise ValueError(f"participant {self.id!r} is not in a diagram yet, add it before sending from it")
        self.chart.add(Message(self, other, text, arrow, activate, deactivate))
        return self.chart._participant(other)

    def render(self) -> str:
        return f"{self.KIND} {self.id}" + ("" if self.label == self.id else f" as {self.label}")


class Actor(Participant):
    """A lifeline drawn as a stick figure, for a person."""
    KIND = "actor"


class ParticipantGroup:
    """A labelled box around participants. color is a CSS color name or rgb(...)."""

    def __init__(self, label: str, *participants: Participant, color: str | None = None):
        if not all(isinstance(p, Participant) for p in participants):
            raise TypeError("a ParticipantGroup holds only participants and actors")
        if color is not None and not COLOR.fullmatch(color):
            raise ValueError(f"a group color is a CSS color name or rgb(...), not {color!r}")
        self.label, self.participants, self.color = _text(label, "a group label"), list(participants), color


class Message:
    """An arrow from a to b. arrow is one of ARROWS. activate starts b's activation bar;
    deactivate ends a's, the sender's, as in a reply."""

    def __init__(self, a: Participant | str, b: Participant | str, text: str, arrow: str = "call",
                 activate: bool = False, deactivate: bool = False):
        if activate and deactivate:
            raise ValueError("a message can activate its receiver or deactivate its sender, not both")
        self.a, self.b, self.text = a, b, _text(text, "a message")
        self.arrow, self.activate, self.deactivate = _pick(arrow, ARROWS, "arrow"), activate, deactivate


class Note:
    """A note over one or two participants (pass a tuple for two), or left or right of one."""

    def __init__(self, over: Participant | str | tuple, text: str, side: str = "over"):
        self.over = tuple(over) if isinstance(over, (tuple, list)) else (over,)
        self.side, self.text = _pick(side, SIDES, "note side"), _text(text, "a note")
        most = 2 if side == "over" else 1
        if not 1 <= len(self.over) <= most:
            raise ValueError(f"a note {side} needs {'one or two participants' if most == 2 else 'one participant'}")


class _Block:
    KIND = ""

    def __init__(self, label: str, *items):
        self.label, self.items = _text(label, f"a {self.KIND} label"), list(items)


class Loop(_Block):
    """Messages that repeat."""
    KIND = "loop"


class Opt(_Block):
    """Messages that happen only sometimes."""
    KIND = "opt"


class Break(_Block):
    """Messages that end the sequence, such as an error path."""
    KIND = "break"


class Highlight(_Block):
    """A colored background behind messages. color is rgb(...) or rgba(...)."""
    KIND = "rect"

    def __init__(self, color: str, *items):
        if not RGB.fullmatch(color):
            raise ValueError(f"a highlight color is rgb(...) or rgba(...), not {color!r}")
        super().__init__(color, *items)


class Case:
    """One branch of an Alt, Par or Critical: a label and its messages."""

    def __init__(self, label: str, *items):
        self.label, self.items = _text(label, "a case label"), list(items)


class _Branches:
    KIND, JOIN = "", ""

    def __init__(self, *cases: Case):
        if not cases or not all(isinstance(c, Case) for c in cases):
            raise TypeError(f"{type(self).__name__} takes one or more Case(label, ...) items")
        self.cases = cases


class Alt(_Branches):
    """Alternatives: the first case, else the next."""
    KIND, JOIN = "alt", "else"


class Par(_Branches):
    """Cases that happen at the same time."""
    KIND, JOIN = "par", "and"


class Critical(_Branches):
    """A critical region; each later case is what happens if it can't complete."""
    KIND, JOIN = "critical", "option"


class Sequence(Diagram):
    def __init__(self, *items, autonumber: bool = False):
        self.autonumber = autonumber
        self._heads: list = []
        self._body: list = []
        self._ids: dict[str, Participant] = {}
        self._active: dict[str, int] = {}
        self.add(*items)

    def add(self, *items) -> None:
        """Add participants, groups of them, messages, notes and blocks, in order.
        Messages may name participants that come later in the same call."""
        heads = [it for it in items if isinstance(it, (Participant, ParticipantGroup))]
        body = [it for it in items if not isinstance(it, (Participant, ParticipantGroup))]
        for it in heads:
            for p in it.participants if isinstance(it, ParticipantGroup) else [it]:
                self._register(p)
        for it in body:
            self._check(it)
        self._heads += heads
        self._body += body

    def participant(self, key: str, label: str | None = None) -> Participant:
        p = Participant(key, label)
        self.add(p)
        return p

    def actor(self, key: str, label: str | None = None) -> Actor:
        p = Actor(key, label)
        self.add(p)
        return p

    def _register(self, p: Participant) -> None:
        if p.chart is not None:
            raise ValueError(f"participant {p.id!r} is already in a diagram")
        if p.id in self._ids:
            raise ValueError(f"participant {p.id!r} already exists")
        p.chart, self._ids[p.id] = self, p

    def _participant(self, ref: Participant | str) -> Participant:
        if isinstance(ref, str):
            if _id(ref) not in self._ids:
                raise ValueError(f"no participant with key {ref!r} in this diagram")
            return self._ids[_id(ref)]
        if self._ids.get(ref.id) is not ref:
            raise ValueError(f"participant {ref.id!r} belongs to another diagram")
        return ref

    def _check(self, it) -> None:
        if isinstance(it, Message):
            a, b = self._participant(it.a), self._participant(it.b)
            if it.deactivate:
                if not self._active.get(a.id):
                    raise ValueError(f"{a.id!r} isn't active, so this message can't deactivate it. Mermaid "
                                     "counts activations in order, straight across alt branches, so "
                                     "deactivate once, after the branches")
                self._active[a.id] -= 1
            if it.activate:
                self._active[b.id] = self._active.get(b.id, 0) + 1
        elif isinstance(it, Note):
            for p in it.over:
                self._participant(p)
        elif isinstance(it, _Block):
            for x in it.items:
                self._check(x)
        elif isinstance(it, _Branches):
            for case in it.cases:
                for x in case.items:
                    self._check(x)
        else:
            raise TypeError(f"can't add {it!r}, expected a participant, group, message, note or block")

    def render(self) -> str:
        out = ["sequenceDiagram"] + (["  autonumber"] if self.autonumber else [])
        for it in self._heads:
            if isinstance(it, ParticipantGroup):
                out.append(f"  box {it.color or 'transparent'} {it.label}")
                out += [f"    {p.render()}" for p in it.participants]
                out.append("  end")
            else:
                out.append(f"  {it.render()}")
        self._walk(self._body, "  ", out)
        return "\n".join(out)

    def _walk(self, items: list, pad: str, out: list[str]) -> None:
        for it in items:
            if isinstance(it, Message):
                a, b = self._participant(it.a).id, self._participant(it.b).id
                mark = "+" if it.activate else "-" if it.deactivate else ""
                out.append(f"{pad}{a}{ARROWS[it.arrow]}{mark}{b}: {it.text}".rstrip())
            elif isinstance(it, Note):
                ids = [self._participant(p).id for p in it.over]
                where = "over " + ",".join(ids) if it.side == "over" else f"{it.side} of {ids[0]}"
                out.append(f"{pad}Note {where}: {it.text}")
            elif isinstance(it, _Block):
                out.append(f"{pad}{it.KIND} {it.label}")
                self._walk(it.items, pad + "  ", out)
                out.append(f"{pad}end")
            else:
                for i, case in enumerate(it.cases):
                    out.append(f"{pad}{it.JOIN if i else it.KIND} {case.label}")
                    self._walk(case.items, pad + "  ", out)
                out.append(f"{pad}end")
