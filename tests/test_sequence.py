"""Sequence diagrams: participants, messages, notes and blocks."""
import pytest

from mermaid_kit.sequence import (Actor, Alt, Break, Case, Critical, Highlight, Loop, Message, Note, Opt, Par,
                                  Participant, ParticipantGroup, Sequence)


def test_one_call_builds_the_whole_diagram():
    d = Sequence(
        ParticipantGroup("Clients", Actor("user", "Customer"), Participant("web-app", "Web app"), color="Aqua"),
        Participant("api", "orders-api"),
        Message("user", "web-app", "Clicks buy"),
        Message("web-app", "api", "POST /orders", activate=True),
        Message("api", "web-app", "201", "reply", deactivate=True),
        Message("api", "bus", "order.created", "async"),
        Participant("bus"),
        Note(("web-app", "api"), "crosses both"),
        Note("api", "validates first", side="left"),
        Loop("every 5m", Message("web-app", "api", "poll")),
        Alt(Case("valid", Message("api", "web-app", "ok")), Case("invalid", Message("api", "web-app", "no"))),
        autonumber=True)
    assert d.render() == "\n".join([
        "sequenceDiagram",
        "  autonumber",
        "  box Aqua Clients",
        "    actor user as Customer",
        "    participant web_app as Web app",
        "  end",
        "  participant api as orders-api",
        "  participant bus",
        "  user->>web_app: Clicks buy",
        "  web_app->>+api: POST /orders",
        "  api-->>-web_app: 201",
        "  api-)bus: order.created",
        "  Note over web_app,api: crosses both",
        "  Note left of api: validates first",
        "  loop every 5m",
        "    web_app->>api: poll",
        "  end",
        "  alt valid",
        "    api->>web_app: ok",
        "  else invalid",
        "    api->>web_app: no",
        "  end",
    ])


def test_step_by_step_with_chained_calls():
    d = Sequence()
    user, web, api = d.actor("user"), d.participant("web"), d.participant("api")
    user.call(web, "buy").call(api, "POST /orders")
    api.reply(web, "201")
    web.send("api", "audit")
    assert d.render().split("\n")[4:] == [
        "  user->>web: buy", "  web->>api: POST /orders", "  api-->>web: 201", "  web-)api: audit"]


def test_every_arrow_and_block_kind():
    arrows = ["call", "reply", "async", "async_reply", "lost", "lost_reply", "line", "dotted_line"]
    d = Sequence(Participant("a"), Participant("b"), *[Message("a", "b", k, k) for k in arrows],
                 Opt("maybe", Message("a", "b", "x")), Break("stop", Message("a", "b", "x")),
                 Highlight("rgb(240, 240, 255)", Message("a", "b", "x")),
                 Par(Case("one", Message("a", "b", "x")), Case("two", Message("b", "a", "y"))),
                 Critical(Case("lock", Message("a", "b", "x")), Case("timeout", Message("a", "b", "y"))))
    out = d.render()
    for line in ["a->>b: call", "a-->>b: reply", "a-)b: async", "a--)b: async_reply", "a-xb: lost",
                 "a--xb: lost_reply", "a->b: line", "a-->b: dotted_line", "opt maybe", "break stop",
                 "rect rgb(240, 240, 255)", "par one", "and two", "critical lock", "option timeout"]:
        assert f"  {line}\n" in out + "\n"


def test_box_without_a_color_is_transparent():
    d = Sequence(ParticipantGroup("Aqua", Participant("a")))
    assert "  box transparent Aqua" in d.render()


@pytest.mark.parametrize("build, error", [
    (lambda: Sequence(Message("a", "b", "x")), "no participant with key 'a'"),
    (lambda: Sequence(Participant("a"), Participant("a")), "participant 'a' already exists"),
    (lambda: Message("a", "b", "x", "teleport"), "unknown arrow 'teleport'"),
    (lambda: Message("a", "b", "x", activate=True, deactivate=True), "not both"),
    (lambda: Sequence(Participant("a"), Participant("b"), Message("a", "b", "x", deactivate=True)),
     "'a' isn't active"),
    (lambda: Message("a", "b", "x; y"), "can't contain ';'"),
    (lambda: Note("a", "x", side="above"), "unknown note side 'above'"),
    (lambda: Note(("a", "b"), "x", side="left"), "needs one participant"),
    (lambda: Alt(), "one or more Case"),
    (lambda: Alt(Message("a", "b", "x")), "one or more Case"),
    (lambda: Highlight("#eee"), "rgb"),
    (lambda: ParticipantGroup("x", Message("a", "b", "c")), "only participants"),
    (lambda: Sequence("a"), "can't add 'a'"),
])
def test_mistakes_raise_early(build, error):
    with pytest.raises((ValueError, TypeError), match=error):
        build()


def test_a_participant_belongs_to_one_diagram():
    a = Participant("a")
    Sequence(a)
    with pytest.raises(ValueError, match="already in a diagram"):
        Sequence(a)
    with pytest.raises(ValueError, match="not in a diagram"):
        Participant("b").call(a, "x")
