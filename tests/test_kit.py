"""The builder: nodes, edges, groups, line styles, labels."""
import unittest

from mermaid_kit import Edge, Flowchart, Group, Line, Node


class FlowchartTest(unittest.TestCase):
    def test_nodes_edges_and_chaining(self):
        d = Flowchart("LR")
        web = d.node("web-app", "Web app", shape="round")
        api = d.node("api")
        db = d.node("db", "Orders", shape="cylinder")
        web.to(api, "GET /orders").to(db)
        self.assertEqual(d.render(), "\n".join([
            "flowchart LR",
            '  web_app("Web app")',
            '  api["api"]',
            '  db[("Orders")]',
            '  web_app -->|"GET /orders"| api',
            "  api --> db",
        ]))

    def test_line_kinds_colors_classes_and_groups(self):
        d = Flowchart()
        d.style("ext", "fill:#fff,stroke-dasharray:4 3")
        with d.group("Edge") as edge:
            web = edge.node("web", cls="ext")
        svc = d.node("svc")
        web.thick(svc, "cmd", color="#1d2bd8")
        svc.dotted(web, "evt", color="#d9480f")
        out = d.render()
        self.assertIn('  subgraph g0["Edge"]\n    web["web"]:::ext\n  end', out)
        self.assertIn('  web ==>|"cmd"| svc', out)
        self.assertIn('  svc -.->|"evt"| web', out)
        self.assertIn("  linkStyle 0 stroke:#1d2bd8,stroke-width:3px", out)
        self.assertIn("  linkStyle 1 stroke:#d9480f", out)
        self.assertIn("  classDef ext fill:#fff,stroke-dasharray:4 3", out)

    def test_width_overrides_default(self):
        d = Flowchart()
        a, b = d.node("a"), d.node("b")
        a.dotted(b, color="#000", width="1.5px")
        a.thick(b, width="5px")
        out = d.render()
        self.assertIn("  linkStyle 0 stroke:#000,stroke-width:1.5px", out)
        self.assertIn("  linkStyle 1 stroke-width:5px", out)

    def test_line_style_is_reusable(self):
        d = Flowchart()
        purple = Line("dotted", color="#7c3aed", width="3px")
        a, b, c = d.node("a"), d.node("b"), d.node("c")
        a.to(b, "x", purple).to(c, line=purple)
        a.to(c, line=purple, width="1px")  # an explicit argument overrides the style
        out = d.render()
        self.assertIn('  a -.->|"x"| b\n  b -.-> c\n  a -.-> c', out)
        self.assertIn("  linkStyle 0 stroke:#7c3aed,stroke-width:3px\n"
                      "  linkStyle 1 stroke:#7c3aed,stroke-width:3px\n"
                      "  linkStyle 2 stroke:#7c3aed,stroke-width:1px", out)

    def test_line_rejects_unknown_kind(self):
        with self.assertRaises(ValueError):
            Line("wavy")

    def test_whole_diagram_in_one_call(self):
        purple = Line("dotted", "#7c3aed", "3px")
        api = Node("api")
        d = Flowchart(
            "LR",
            Group("Edge",
                  Node("web", "Web app", shape="round", cls="ext"),
                  Group("Inner", Node("cli"))),
            api,
            Edge("web", api, "GET"),
            Edge("cli", "web", line=purple),
            styles={"ext": "stroke-dasharray:4 3"},
        )
        self.assertEqual(d.render(), "\n".join([
            "flowchart LR",
            '  subgraph g0["Edge"]',
            '    web("Web app"):::ext',
            '    subgraph g1["Inner"]',
            '      cli["cli"]',
            "    end",
            "  end",
            '  api["api"]',
            '  web -->|"GET"| api',
            "  cli -.-> web",
            "  linkStyle 1 stroke:#7c3aed,stroke-width:3px",
            "  classDef ext stroke-dasharray:4 3",
        ]))
        api.to(d.node("db"))  # nodes passed in still chain afterwards
        self.assertIn("  api --> db", d.render())

    def test_groups_nest_step_by_step(self):
        d = Flowchart()
        with d.group("Outer") as outer:
            inner = outer.group("Inner")
            inner.node("a")
        self.assertIn('  subgraph g0["Outer"]\n    subgraph g1["Inner"]\n      a["a"]\n    end\n  end',
                      d.render())

    def test_nesting_errors(self):
        with self.assertRaises(ValueError):
            Flowchart("LR", Node("a"), Edge("a", "missing"))
        a = Node("a")
        Flowchart("TD", a)
        with self.assertRaises(ValueError):
            Flowchart("TD", a)  # a node belongs to one chart
        with self.assertRaises(ValueError):
            Node("loose").to(Node("other"))  # not in a chart yet
        with self.assertRaises(ValueError):
            Flowchart(Node("a"))  # direction comes first

    def test_quotes_are_escaped(self):
        d = Flowchart()
        d.node("a", 'say "hi"')
        self.assertIn('a["say #quot;hi#quot;"]', d.render())

    def test_rejects_labels_github_cannot_render(self):
        d = Flowchart()
        a, b = d.node("a"), d.node("b")
        with self.assertRaises(ValueError):
            a.to(b, "1. send")
        with self.assertRaises(ValueError):
            d.node("c", "x; y")

    def test_rejects_duplicate_keys_and_foreign_nodes(self):
        d = Flowchart()
        a = d.node("a")
        with self.assertRaises(ValueError):
            d.node("a")
        with self.assertRaises(ValueError):
            a.to(Flowchart().node("x"))

    def test_markdown_wraps_in_fence(self):
        d = Flowchart()
        d.node("a")
        self.assertEqual(d.markdown(), '```mermaid\nflowchart TD\n  a["a"]\n```')
