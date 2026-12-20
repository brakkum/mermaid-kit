"""Lint rules for hand-written mermaid, and finding blocks in Markdown."""
from mermaid_kit import blocks, lint


def test_clean_flowchart_has_no_problems():
    assert lint('flowchart TD\n  a -->|"1 · go"| b\n') == []


def test_semicolon_is_a_problem_with_its_line():
    assert [n for n, _ in lint("flowchart TD\n  a --> b; b --> c\n")] == [2]


def test_list_label_is_a_problem_in_flowcharts():
    problems = lint('flowchart TD\n  a["1. send"] --> b\n')
    assert [n for n, _ in problems] == [2]
    assert "Markdown list" in problems[0][1]


def test_entity_semicolons_are_not_separators():
    assert lint('flowchart TD\n  a["say #quot;hi#quot; #35;1"] --> b\n') == []


def test_list_label_in_expanded_shape_syntax():
    assert [n for n, _ in lint('flowchart TD\n  a@{ shape: doc, label: "1. send" }\n')] == [2]


def test_list_label_is_fine_outside_flowcharts():
    assert lint("sequenceDiagram\n  A->>B: 1. send\n") == []


def test_blocks_finds_each_mermaid_block_and_its_first_line():
    md = "# T\n\n```mermaid\nflowchart TD\n  a --> b\n```\n\ntext\n\n```mermaid\npie\n```\n"
    assert blocks(md) == [(4, "flowchart TD\n  a --> b\n"), (11, "pie\n")]
