"""Entity relationship diagrams: entities, columns and relationships."""
import pytest

from mermaid_kit.er import Column, ERDiagram, Entity, Relationship


def test_one_call_builds_the_whole_diagram():
    d = ERDiagram(
        Entity("customer",
               Column("id", "uuid", "PK"),
               Column("email", "varchar(255)", "UK", comment="lowercased"),
               label="Customer account"),
        Entity("order-item", Column("order_id", "uuid", "PK", "FK"), Column("tags", "string[]")),
        Entity("note"),
        Relationship("customer", "order-item", "places"),
        Relationship("order-item", "note", "has", "one_or_more", "zero_or_one", identifying=False),
        direction="LR")
    assert d.render() == "\n".join([
        "erDiagram",
        "  direction LR",
        '  customer["Customer account"] {',
        "    uuid id PK",
        '    varchar(255) email UK "lowercased"',
        "  }",
        '  order_item["order-item"] {',
        "    uuid order_id PK, FK",
        "    string[] tags",
        "  }",
        "  note",
        '  customer ||--o{ order_item : "places"',
        '  order_item }|..o| note : "has"',
    ])


def test_step_by_step_and_every_cardinality():
    d = ERDiagram()
    a = d.entity("a")
    b = d.entity("b", Column("id", "int"))
    a.to(b)
    for count in ("zero_or_one", "one", "zero_or_more", "one_or_more"):
        b.to(a, count, count, count)
    assert d.render().split("\n")[5:] == [
        '  a ||--o{ b : ""',
        '  b |o--o| a : "zero_or_one"',
        '  b ||--|| a : "one"',
        '  b }o--o{ a : "zero_or_more"',
        '  b }|--|{ a : "one_or_more"',
    ]


@pytest.mark.parametrize("build, error", [
    (lambda: ERDiagram(Relationship("a", "b")), "no entity with key 'a'"),
    (lambda: ERDiagram(Entity("a"), Entity("a")), "entity 'a' already exists"),
    (lambda: Relationship("a", "b", a_count="many"), "unknown count 'many'"),
    (lambda: Relationship("a", "b", 'say "hi"'), "can't contain '\"'"),
    (lambda: Column("id", "2int"), "column type"),
    (lambda: Column("my id", "int"), "column name"),
    (lambda: Column("id", "int", "PRIMARY"), "unknown key 'PRIMARY'"),
    (lambda: Entity("a", "id"), "only columns"),
    (lambda: ERDiagram(direction="TD"), "unknown direction 'TD'"),
    (lambda: ERDiagram("a"), "can't add 'a'"),
])
def test_mistakes_raise_early(build, error):
    with pytest.raises((ValueError, TypeError), match=error):
        build()
