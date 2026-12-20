"""Architecture diagrams: services, junctions, groups and side-anchored edges."""
import pytest

from mermaid_kit.architecture import Architecture, Edge, Group, Junction, Service


def test_one_call_builds_the_whole_diagram():
    d = Architecture(
        Service("web", "Web app", icon="internet"),
        Group("Orders",
              Service("orders-api", "orders-api"),
              Group("Data", Service("db", "Orders DB", icon="database"), icon="disk"),
              Junction("fan")),
        Edge("web", "orders-api", label="POST /orders"),
        Edge("orders-api", "db", "BT", arrow="none"),
        Edge("orders-api", "fan", "RL", arrow="both"),
        Edge("fan", "web", "TB", arrow="from", a_group=True))
    assert d.render() == "\n".join([
        "architecture-beta",
        "  service web(internet)[Web app]",
        "  group g0(cloud)[Orders]",
        "  service orders_api(server)[orders-api] in g0",
        "  group g1(disk)[Data] in g0",
        "  service db(database)[Orders DB] in g1",
        "  junction fan in g0",
        "  web:R -[POST /orders]-> L:orders_api",
        "  orders_api:B -- T:db",
        "  orders_api:R <--> L:fan",
        "  fan{group}:T <-- B:web",
    ])


def test_step_by_step():
    d = Architecture()
    with d.group("Edge", icon="internet") as edge:
        cdn = edge.service("cdn", icon="logos:cloudflare")
    api = d.service("api")
    cdn.to(api, label="proxies").to(d.junction("j"), "BT")
    assert d.render().split("\n")[1:] == [
        "  group g0(internet)[Edge]",
        "  service cdn(logos:cloudflare)[cdn] in g0",
        "  service api(server)[api]",
        "  junction j",
        "  cdn:R -[proxies]-> L:api",
        "  api:B --> T:j",
    ]


@pytest.mark.parametrize("build, error", [
    (lambda: Architecture(Edge("a", "b")), "no service or junction with key 'a'"),
    (lambda: Architecture(Service("a"), Junction("a")), "'a' already exists"),
    (lambda: Architecture(Service("a"), Service("b"), Edge("a", "b"), Edge("a", "b", "TB")),
     "already an edge from 'a' to 'b'"),
    (lambda: Architecture(Service("a"), Service("b"), Edge("a", "b", a_group=True)), "'a' is not in a group"),
    (lambda: Edge("a", "b", "RX"), "two letters from L, R, T, B"),
    (lambda: Edge("a", "b", arrow="up"), "unknown arrow 'up'"),
    (lambda: Service("a", "x [1]"), "can't contain '\\['"),
    (lambda: Service("a", icon="bad icon"), "icon"),
    (lambda: Group("x", Edge("a", "b"), Service("a")), None),
    (lambda: Architecture("a"), "can't add 'a'"),
])
def test_mistakes_raise_early(build, error):
    if error is None:
        build()  # an edge inside a group may name a service that comes later in the same call
        return
    with pytest.raises((ValueError, TypeError), match=error):
        build()
