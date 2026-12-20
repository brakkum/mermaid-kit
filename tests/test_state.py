"""State diagrams: states, transitions, composites, pseudo states and notes."""
import pytest

from mermaid_kit.state import END, START, Choice, Composite, Fork, Join, Note, State, StateDiagram, Transition


def test_one_call_builds_the_whole_diagram():
    d = StateDiagram(
        State("queued", "Queued for send"),
        Composite("sending", State("handoff"), Transition(START, "handoff"), Transition("handoff", END),
                  label="Sending now"),
        State("sent", cls="done"),
        Choice("ok"),
        Transition(START, "queued"),
        Transition("queued", "sending", "dispatch"),
        Transition("sending", "ok"),
        Transition("ok", "sent", "accepted"),
        Note("sent", "the carrier took it"),
        Transition("sent", END),
        direction="LR", styles={"done": "fill:#d3f9d8"})
    assert d.render() == "\n".join([
        "stateDiagram-v2",
        "  direction LR",
        '  state "Queued for send" as queued',
        '  state "Sending now" as sending {',
        "    handoff",
        "    [*] --> handoff",
        "    handoff --> [*]",
        "  }",
        "  sent",
        "  state ok <<choice>>",
        "  [*] --> queued",
        "  queued --> sending: dispatch",
        "  sending --> ok",
        "  ok --> sent: accepted",
        "  note right of sent: the carrier took it",
        "  sent --> [*]",
        "  classDef done fill:#d3f9d8",
        "  class sent done",
    ])


def test_step_by_step_puts_transitions_where_both_states_live():
    d = StateDiagram()
    a = d.state("a")
    inner = d.composite("inner")
    b, c = inner.state("b"), inner.state("c")
    a.to(b, "in").to(c).to(END)
    d.add(Fork("split"), Join("merge"))
    assert d.render() == "\n".join([
        "stateDiagram-v2",
        "  a",
        "  state inner {",
        "    b",
        "    c",
        "    b --> c",
        "    c --> [*]",
        "  }",
        "  a --> b: in",
        "  state split <<fork>>",
        "  state merge <<join>>",
    ])


@pytest.mark.parametrize("build, error", [
    (lambda: StateDiagram(Transition("a", "b")), "no state with key 'a'"),
    (lambda: StateDiagram(State("a"), State("a")), "state 'a' already exists"),
    (lambda: StateDiagram(State("a"), Composite("x", State("a"))), "state 'a' already exists"),
    (lambda: State("a", 'say "hi"'), "can't contain '\"'"),
    (lambda: Transition("a", "b", "x; y"), "can't contain ';'"),
    (lambda: Note("a", "x", side="over"), "unknown note side 'over'"),
    (lambda: StateDiagram(direction="TD"), "unknown direction 'TD'"),
    (lambda: StateDiagram("a"), "can't add 'a'"),
    (lambda: State("a").to(State("b")), "not in a diagram"),
])
def test_mistakes_raise_early(build, error):
    with pytest.raises((ValueError, TypeError), match=error):
        build()
