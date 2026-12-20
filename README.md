# mermaid-kit

Build mermaid flowcharts from Python objects, lint mermaid text, and write diagrams as text, Markdown or HTML. None of those needs anything installed beyond Python 3.10+, with no dependencies. Image output (svg, png or pdf) is optional and needs Node, because it runs the mermaid CLI.

## Install

```bash
uv add "mermaid-kit @ git+<this repo's URL>@v0.1.0"    # or: pip install "git+<url>@v0.1.0"
```

For development, run `uv sync`, then `.venv/bin/python -m pytest`.

## Command line

```bash
mermaid-kit check docs/*.md diagram.mmd          # lint .mmd files and every mermaid block in .md files
mermaid-kit check --parse docs/arch.md           # ...and parse each clean diagram with the mermaid CLI
mermaid-kit render diagram.mmd diagram.html      # write as .mmd, .md, .html, .svg, .png or .pdf
mermaid-kit render one-block.md out.svg --background transparent --scale 2
```

`python -m mermaid_kit` works the same way.

- **`check`** prints `file:line: message` for each problem, then a count. It exits 1 if it found anything. Line numbers point into the original `.md` file.
- **`render`** takes a `.mmd` file or a `.md` file with exactly one mermaid block. A `.md` with more blocks is refused with exit code 2.

## Python

The builder has two ways to build a chart, and you can mix them:

- **In one call:** the whole diagram is a nested expression.
- **Step by step:** create nodes on the chart, then connect them with methods.

```python
from mermaid_kit import Box, Cylinder, Edge, Flowchart, Group, Line, Round

evt = Line("dotted", color="#d9480f", width="2px")   # a reusable edge style
cmd = Line("thick", color="#1d2bd8")

# In one call
d = Flowchart("LR",
    Group("Edge", Round("web", "Web app", cls="ext")),
    Group("Platform",
        Group("Orders", Box("orders-api"), Cylinder("t_orders", "orders.order")),
        Group("Email", Box("mailer"))),
    Edge("web", "orders-api", "POST /orders"),
    Edge("orders-api", "t_orders", "orders.order.created", evt),
    Edge("orders-api", "mailer", "email.message.send", cmd),
    styles={"ext": "fill:#fff,stroke-dasharray:4 3"})

# Step by step
d = Flowchart("LR")
d.style("ext", "fill:#fff,stroke-dasharray:4 3")
with d.group("Edge") as g:
    web = g.node("web", "Web app", shape="round", cls="ext")
api = d.node("orders-api")
web.to(api, "POST /orders").to(d.node("t_orders", "orders.order", shape="cylinder"), "orders.order.created", evt)

print(d.markdown())      # a fenced block for a .md file
d.save("flow.html")      # a page that draws it; or .md / .mmd; nothing to install
d.save("flow.png")       # or .svg / .pdf; needs the mermaid CLI
```

For larger diagrams, keep a `Line` for each kind of arrow, such as HTTP, command or event, in one table, and build step by step from your data.

## Flowchart

`Flowchart(direction="TD", *items, styles=None)`

- `direction` comes first. It is one of `TD`, `TB`, `BT`, `LR` or `RL`; anything else raises `ValueError`. That includes a `Node` passed by mistake in its place.
- `items` are `Node`, `Group` and `Edge` objects. They are added as `add(*items)` would add them.
- `styles` maps class names to CSS. Each pair works like a call to `style()`.

| Method | Returns | Does |
|---|---|---|
| `add(*items)` | `None` | Adds nodes, groups (with everything inside them) and edges. See [Adding items](#adding-items). |
| `node(key, label=None, shape="box", cls=None)` | `Node` | Same as `add(Node(...))`, and returns the node. |
| `group(title)` | `Group` | Same as `add(Group(title))`, and returns the group. |
| `style(name, css)` | `None` | Adds `classDef name css`. A node picks the class up with `cls=name`. Defining the same name again replaces its CSS. |
| `render()` | `str` | The mermaid text, starting `flowchart <direction>`. |
| `markdown()` | `str` | `render()` wrapped in a ```` ```mermaid ```` fence. |
| `html(title="Diagram")` | `str` | A standalone page that draws the chart in the browser. See [HTML](#html). |
| `save(path, background="white", scale=2)` | `Path` | Writes `.mmd`, `.md`, `.html`, or an image. See [Saving](#saving). |

`render()` writes the parts in this order:

1. nodes and groups, in the order they were added, with each group's contents nested and indented inside it;
2. the edges, in the order they were drawn;
3. the `linkStyle` lines;
4. the `classDef` lines.

### Adding items

- A `Node` or `Group` can belong to only one chart. Adding it a second time, to the same chart or another one, raises `ValueError`.
- When you add a group, everything inside it is added too, including nested groups and their edges.
- The edges in one `add` call, or one `Flowchart(...)` call, are drawn after all the nodes in that call. So an `Edge` can name a node that appears later in the same call.
- Any other object raises `TypeError`.

## Node

`Node(key, label=None, shape=None, cls=None)`, where a missing shape means `box`. Each shape also has its own class; see [Shapes](#shapes).

| Argument | Meaning |
|---|---|
| `key` | The node's identity. Every character that is not a word character becomes `_` to make the mermaid id, so `web-app` becomes `web_app`. If a chart already has a node with the same id, adding this one raises `ValueError`. |
| `label` | The text shown on the node. Defaults to `key`. |
| `shape` | One of the shape names in [Shapes](#shapes). |
| `cls` | A class name from `style()` or `styles`. It renders as `:::cls`. |

### Shapes

Each shape has its own `Node` subclass. A shape class takes `(key, label=None, cls=None)`, so `Cylinder("db", "Orders")` is the same as `Node("db", "Orders", shape="cylinder")`. Use whichever reads better; both work everywhere a node does.

| Class | `shape` | Renders as | Draws |
|---|---|---|---|
| `Box` | `box` (default) | `id["label"]` | rectangle |
| `Round` | `round` | `id("label")` | rounded rectangle |
| `Stadium` | `stadium` | `id(["label"])` | pill |
| `Subroutine` | `subroutine` | `id[["label"]]` | rectangle with double sides |
| `Cylinder` | `cylinder` | `id[("label")]` | database or topic |
| `Circle` | `circle` | `id(("label"))` | circle |
| `DoubleCircle` | `double_circle` | `id((("label")))` | circle inside a circle |
| `Asymmetric` | `asymmetric` | `id>"label"]` | flag, notched on the left |
| `Diamond` | `diamond` | `id{"label"}` | decision |
| `Hexagon` | `hexagon` | `id{{"label"}}` | hexagon |
| `Parallelogram` | `parallelogram` | `id[/"label"/]` | leaning right (input/output) |
| `ParallelogramAlt` | `parallelogram_alt` | `id[\"label"\]` | leaning left |
| `Trapezoid` | `trapezoid` | `id[/"label"\]` | wide at the bottom |
| `TrapezoidAlt` | `trapezoid_alt` | `id[\"label"/]` | wide at the top |

`Node.SHAPES` maps each shape name to its syntax. An unknown shape raises `ValueError`.

These are mermaid's classic shapes, which every mermaid version draws.

#### Shapes added in mermaid 11.3

These render as `id@{ shape: <mermaid name>, label: "label" }`. Each one's "Meaning" is the flowchart meaning mermaid's docs give the shape.

| Class | `shape` | Mermaid name | Meaning |
|---|---|---|---|
| `NotchedRectangle` | `notched_rectangle` | `notch-rect` | card |
| `Hourglass` | `hourglass` | `hourglass` | collate * |
| `LightningBolt` | `lightning_bolt` | `bolt` | communication link * |
| `CurlyBrace` | `curly_brace` | `brace` | comment |
| `CurlyBraceRight` | `curly_brace_right` | `brace-r` | comment, brace on the right |
| `CurlyBraces` | `curly_braces` | `braces` | comment, braces on both sides |
| `HalfRoundedRectangle` | `half_rounded_rectangle` | `delay` | delay |
| `HorizontalCylinder` | `horizontal_cylinder` | `h-cyl` | direct access storage |
| `LinedCylinder` | `lined_cylinder` | `lin-cyl` | disk storage |
| `CurvedTrapezoid` | `curved_trapezoid` | `curv-trap` | display |
| `DividedRectangle` | `divided_rectangle` | `div-rect` | divided process |
| `Document` | `document` | `doc` | document |
| `Triangle` | `triangle` | `tri` | extract |
| `FilledRectangle` | `filled_rectangle` | `fork` | fork or join * |
| `WindowPane` | `window_pane` | `win-pane` | internal storage |
| `FilledCircle` | `filled_circle` | `f-circ` | junction * |
| `LinedDocument` | `lined_document` | `lin-doc` | lined document |
| `LinedRectangle` | `lined_rectangle` | `lin-rect` | lined or shaded process |
| `NotchedPentagon` | `notched_pentagon` | `notch-pent` | loop limit |
| `FlippedTriangle` | `flipped_triangle` | `flip-tri` | manual file |
| `SlopedRectangle` | `sloped_rectangle` | `sl-rect` | manual input |
| `StackedDocument` | `stacked_document` | `docs` | multiple documents |
| `StackedRectangle` | `stacked_rectangle` | `st-rect` | multiple processes |
| `Flag` | `flag` | `flag` | paper tape |
| `SmallCircle` | `small_circle` | `sm-circ` | start * |
| `FramedCircle` | `framed_circle` | `fr-circ` | stop * |
| `BowTieRectangle` | `bow_tie_rectangle` | `bow-rect` | stored data |
| `CrossedCircle` | `crossed_circle` | `cross-circ` | summary * |
| `TaggedDocument` | `tagged_document` | `tag-doc` | tagged document |
| `TaggedRectangle` | `tagged_rectangle` | `tag-rect` | tagged process |
| `TextBlock` | `text_block` | `text` | text with no border |

\* Mermaid draws these shapes without their label. The kit still writes the label into the diagram source, so it can be read there.

Things to know about these shapes:

- **They need mermaid 11.3 or later.** The HTML page pins 11.4.1, and mermaid-cli 12 bundles a newer 11.x, so both draw them. Any other viewer, including GitHub's built-in renderer, draws them only if its mermaid is 11.3 or later. Check before using them in a diagram meant for GitHub, or stick to the classic shapes there.
- **Classes go on their own line.** Mermaid rejects `id@{ ... }:::cls`, so for these shapes `cls` becomes a separate `class id cls` line after the edges. You use it exactly as for any other node.
- **Not included:** mermaid's `icon` and `image` nodes. They aren't shapes, and they take extra settings: an icon pack, an image URL, and a size and position.

Mermaid keywords such as `end` or `graph` are not valid ids, and the kit does not guard against them. If a key could be one, give the key a prefix such as `n_`. Group ids are `g0`, `g1` and so on, so don't use those as node keys either.

### Drawing from a node

Once a node is in a chart, its methods draw an arrow from it to `other` and return `other`, so calls chain along a path: `a.to(b).to(c)`. Calling these on a node that is not in a chart yet raises `ValueError`.

| Method | Arrow |
|---|---|
| `to(other, label=None, line="solid", color=None, width=None)` | `-->`, or the arrow for `line` |
| `dotted(other, label=None, color=None, width=None)` | `-.->` |
| `thick(other, label=None, color=None, width=None)` | `==>` |

The arguments mean the same as they do for [`Edge`](#edge). `dotted()` and `thick()` take no `Line`, because each already fixes the kind. To use a style, pass it to `to()`.

## Edge

`Edge(a, b, label=None, line="solid", color=None, width=None)`

An arrow from `a` to `b`. It is drawn when you add it to a chart, either directly or inside a group.

- **`a` and `b`** are each a `Node` object or a node key. A key is looked up in the chart. A key the chart doesn't have raises `ValueError`, and so does a `Node` that belongs to another chart.
- **`label`** renders as `-->|"label"|`.
- **`line`** is a kind name (`solid`, `dotted` or `thick`) or a [`Line`](#line). Any other name raises `ValueError`.
- **`color` and `width`** override the style's own values. Together they become a `linkStyle <n> stroke:<color>,stroke-width:<width>` line, where `n` is the edge's position in the order the edges were drawn.
- A `thick` edge with a colour and no width gets `3px`. With neither a colour nor a width, an edge gets no `linkStyle` line.

## Line

`Line(kind="solid", color=None, width=None)`

A reusable edge style: a kind, a colour and a width bundled into one value. Define it once, then pass it as `line` to `Edge(...)` or `to()`:

```python
purple = Line("dotted", color="#7c3aed", width="3px")
a.to(b, "retry", purple).to(c, line=purple)
a.to(d, line=purple, width="1px")   # an explicit color or width overrides the style's
```

- An unknown kind raises `ValueError` when the `Line` is created, so a bad style fails where it is defined, not where it is used.
- A `Line` is frozen, so one style can be shared across charts safely.

## Group

`Group(title, *items)`

A subgraph. Its `items` are `Node`, `Group` and `Edge` objects, so groups nest to any depth.

| Method | Does |
|---|---|
| `add(*items)` | Adds items. If the group is already in a chart, they are registered with the chart at once. |
| `node(key, label=None, shape="box", cls=None)` | Same as `add(Node(...))`, and returns the node. |
| `group(title)` | Same as `add(Group(title))`, and returns the nested group. |

You can also use a group in a `with` block, as in `with chart.group("Edge") as g: g.node(...)`. The block only makes the scope easy to read: a group is drawn whether or not you use one.

A node inside a group still belongs to the chart, so an edge can connect nodes in any groups. Mermaid draws every edge at the top level, wherever the `Edge` was declared.

## Labels

Every label, whether on a node, an edge or a group title, goes through one check:

- `"` becomes `#quot;`.
- A `;` raises `ValueError`, because it ends a mermaid statement. Use a comma.
- A label that starts like a Markdown list item (`1. `, `1) `, `- `, `* ` or `+ `) raises `ValueError`. GitHub's renderer fails on these with "Unsupported markdown: list". Write `1 · x`.

The same rules are available for mermaid written by hand:

- `lint(text)` returns `[(line, message), ...]`.
  - The list-label rule applies only to flowcharts. It covers both `label: "..."` in the newer shape syntax and the classic bracket forms.
  - A `;` that ends a mermaid entity, such as `#quot;` or `#35;`, is not counted as a statement separator.
- `blocks(markdown)` returns `[(first_line, text), ...]`, one for each mermaid block in a Markdown document.
- `mermaid-kit check` runs both.

A chart that builds without errors also passes `lint`.

## Saving

`chart.save(path)` picks the format from the file suffix. Any suffix not listed below raises `ValueError`.

| Suffix | Writes | Needs |
|---|---|---|
| `.mmd` | the mermaid text, `render()` | nothing |
| `.md` | a fenced mermaid block, `markdown()`, which GitHub draws inline | nothing |
| `.html` | `html(title=<file stem>)`, a page that draws the chart when opened | a browser, which fetches mermaid.js from the CDN |
| `.svg`, `.png`, `.pdf` | an image rendered by the mermaid CLI | Node and the mermaid CLI |

Prefer text and HTML, which need nothing installed. Use an image format only when a real image file is required.

### HTML

`chart.html(title="Diagram")` returns a standalone page:

- **How it draws:** the chart sits in a `<pre class="mermaid">` block, HTML-escaped. mermaid.js, pinned to `MERMAID_CDN` (`mermaid@11.4.1` on jsDelivr), draws it when the page loads.
- **Styling:** it follows the viewer's light or dark mode, and it uses mermaid's `strict` security level.
- **Offline:** viewing it needs internet access for the CDN. There is no local copy of mermaid.js.

Mermaid can only lay out a diagram in a browser, because it measures text to size boxes. That is why a real SVG needs the CLI and its headless Chromium, while the HTML page needs only the browser you open it in.

### Images

Options for `.svg`, `.png` and `.pdf`:

- `background` is any CSS colour or `transparent`.
- `scale` is the device scale factor, which sets the PNG resolution.

`save()` writes the mermaid text to a temp file and runs the mermaid CLI. `mmdc()` builds the command it runs, trying these in order:

1. `$MMDC`;
2. `mmdc` on `PATH`;
3. `npx -y @mermaid-js/mermaid-cli`, which downloads the CLI on first use.

If the CLI exits with an error, `save()` raises `RuntimeError` with the CLI's error output. It does the same if the CLI runs past the timeout: `timeout=` seconds, else `$MERMAID_RENDER_TIMEOUT`, else 180. A first `npx` run downloads about 1.3 GB, mermaid-cli plus Chromium, so install the CLI when you need images.

Measured with mermaid-cli 12.2.0:

| Route | Time per render |
|---|---|
| installed `mmdc` | about 1 s |
| `npx`, warm cache | about 1.4 s |
| `npx`, first run | about 22 s |

### Raw mermaid text

`write(text, path, background="white", scale=2, timeout=None)` does what `save()` does, for any mermaid text, including sequence diagrams and other types the builder doesn't make. `html_page(text, title)` returns the HTML page. `Flowchart.save()` and `Flowchart.html()` are thin wrappers around these two.

## Tests

```bash
uv sync
.venv/bin/python -m pytest -q
```

The suite needs no Node:

- **Images:** the image and `--parse` tests use `tests/fake_mmdc.py`, a stand-in for the CLI. It writes minimal svg, png or pdf files, fails on input containing `BAD`, and sleeps on `SLOW` to exercise the timeout.
- **Text and HTML:** these tests point `MMDC` at a path that doesn't exist, to prove those formats never call the CLI.

To check against the real CLI by hand, run `mermaid-kit check --parse` on a few diagrams and `mermaid-kit render x.mmd x.svg`.
