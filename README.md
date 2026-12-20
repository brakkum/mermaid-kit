# mermaid-kit

Build mermaid flowcharts, sequence, state, entity relationship and architecture diagrams from Python objects, lint mermaid text, and write diagrams as text, Markdown, HTML or images.

- [Requirements](#requirements)
- [Install](#install)
- [Quick start](#quick-start)
- [Command line](#command-line)
- [Reference](#reference): every class and function, by type
- [Tests](#tests)

## Requirements

| Requirement | Version | Pinned in | Installed by |
|---|---|---|---|
| Python | 3.10+ | `pyproject.toml` | pip or uv; the package has no Python dependencies |
| Node | 26 | `.nvmrc`, and `engines` in the bundled `package.json` | `mermaid-kit setup`, through nvm |
| mermaid CLI (`@mermaid-js/mermaid-cli`, command `mmdc`) | 12.2.0 exactly | the bundled `package.json` and `package-lock.json` | `mermaid-kit setup`, through npm |

pip and uv can't install Node or npm packages, so run `mermaid-kit setup` once after installing; see [Install](#install).

**What needs the Node side:** `.svg`, `.png` and `.pdf` output, and `mermaid-kit check --parse`. Without it they fail with an error saying to run `mermaid-kit setup`. Text, Markdown and HTML output and plain `check` never call it, so they work before setup too.

## Install

```bash
uv add "mermaid-kit @ git+https://github.com/brakkum/mermaid-kit@v0.2.1"    # or: pip install "git+https://github.com/brakkum/mermaid-kit@v0.2.1"
mermaid-kit setup                                       # Node 26 and mermaid-cli 12.2.0, for images
```

### `mermaid-kit setup`

`setup` takes three steps.

1. **Find Node 26:**
   - **If nvm is installed** (`$NVM_DIR/nvm.sh`, by default `~/.nvm`), it runs `nvm install 26` and uses that Node. nvm installs the newest 26.x when the machine doesn't already have it.
   - **If not,** it uses `node` on `PATH`, but only if that runs and reports version 26.
   - **Otherwise it stops** with exit code 1. That covers no nvm and no node, a Node that is too old or the wrong version, and nvm failing to install. The message says to install [nvm](https://github.com/nvm-sh/nvm) and rerun, or to install Node 26 yourself.
   - **If the Node it found won't start,** it stops with the error Node printed. On Linux that's usually a missing system library; see [Linux](#linux).
2. **Install the pinned CLI.** It copies the bundled `package.json`, `package-lock.json` and `.npmrc` into `~/.local/share/mermaid-kit`, then runs that Node's `npm ci` there. The folder is `$MERMAID_KIT_HOME` if set, or `$XDG_DATA_HOME/mermaid-kit`.
   - The lockfile pins the whole tree, Puppeteer and the Chromium it downloads included, so every machine renders with the same versions.
   - The `.npmrc` sets `allow-scripts=puppeteer`. Newer npm blocks install scripts by default, and without Puppeteer's, Chromium never downloads and every render fails with "Could not find chrome-headless-shell".
   - It also sets `engine-strict=true`, so `npm ci` refuses any Node but 26.
   - The bundled `package.json` also pins `yauzl`, which Puppeteer uses to unpack Chromium. Without it, Puppeteer needs the system's `unzip`, which slim Linux images lack. Puppeteer only logs a failed download, so `npm ci` would still succeed.
3. **Check and record.** It runs `mmdc --version` and checks the result is 12.2.0, then draws a small test diagram. `--version` never starts the browser, so only the test render shows that Chromium downloaded and can run. If the render fails, setup stops with the browser's error and records nothing. Otherwise it writes the exact Node and `mmdc` paths to `install.json` in that folder.

The kit then runs the CLI as `<node> <mmdc>` from those recorded paths. So renders work in any shell, including agent and CI shells that never load nvm, with no `MMDC` or `PATH` setup.

Setup is safe to rerun: it reinstalls cleanly from the lockfile. A first run downloads Node, if nvm needs it, and Chromium, and takes about 20 seconds.

### Linux

macOS needs nothing beyond nvm. On Linux, Node 26 and Chromium need system libraries that desktops usually have and slim or container images don't. On Debian and Ubuntu, install them once, as root:

```bash
# Debian 13, Ubuntu 24.04 and later
apt-get install -y libatomic1 libnss3 libnspr4 libdbus-1-3 libgbm1 libxkbcommon0 \
  libxcomposite1 libxdamage1 libxfixes3 libxrandr2 fonts-liberation \
  libatk1.0-0t64 libatk-bridge2.0-0t64 libatspi2.0-0t64 libasound2t64 libglib2.0-0t64
# Debian 12, Ubuntu 22.04: the same list, with the last five names lacking "t64"
```

`libatomic1` is for Node itself; the rest are for Chromium, which Puppeteer documents in [its troubleshooting guide](https://pptr.dev/troubleshooting).

Chromium runs in its sandbox, and the kit never turns that off. Two consequences on Linux:

- **Run setup and renders as an ordinary user, not root.** As root Chromium refuses to start ("Running as root without --no-sandbox is not supported"). In a container, add a user and switch to it before running `mermaid-kit setup`.
- **The sandbox needs unprivileged user namespaces.** Where they're blocked, Chromium stops with "No usable sandbox!".
  - **Docker:** its default seccomp profile blocks them. Run the container with a seccomp profile that allows them, for example `--security-opt seccomp=unconfined`.
  - **Ubuntu 23.10 and later:** AppArmor restricts them. Chromium's [AppArmor notes](https://chromium.googlesource.com/chromium/src/+/main/docs/security/apparmor-userns-restrictions.md) give the fixes.

`mermaid-kit setup` ends with a test render, so each of these problems shows up there, with Chromium's own message, rather than at your first render.

For development, run `uv sync`, then `.venv/bin/python -m pytest`. The tests fake nvm, Node, npm and the CLI, so they need no network and no Node. In a checkout, `nvm use` picks Node 26 from `.nvmrc`.

## Quick start

There are two ways to build a chart, and you can mix them:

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

The other diagram types work the same way: build in one call or step by step, then `markdown()`, `html()` or `save()`. See [Other diagram types](#other-diagram-types).

## Command line

```bash
mermaid-kit check docs/*.md diagram.mmd          # lint .mmd files and every mermaid block in .md files
mermaid-kit check --parse docs/arch.md           # ...and parse each clean diagram with the mermaid CLI
mermaid-kit render diagram.mmd diagram.html      # write as .mmd, .md, .html, .svg, .png or .pdf
mermaid-kit render one-block.md out.svg --background transparent --scale 2
mermaid-kit setup                                # install Node 26 and mermaid-cli 12.2.0 for images
```

`python -m mermaid_kit` works the same way.

- **`check`** prints `file:line: message` for each problem, then a count. It exits 1 if it found anything. Line numbers point into the original `.md` file.
- **`render`** takes a `.mmd` file or a `.md` file with exactly one mermaid block. A `.md` with more blocks is refused with exit code 2.
- **`setup`** installs what images need and exits 0, or explains what to install and exits 1. See [`mermaid-kit setup`](#mermaid-kit-setup).

## Reference

The flowchart classes and the functions are importable from `mermaid_kit`. Each other diagram type has its own module, because names such as `Note`, `Group` and `Edge` mean different things in each.

| Type | Names |
|---|---|
| [Other diagram types](#other-diagram-types) | `mermaid_kit.sequence`, `mermaid_kit.state`, `mermaid_kit.er`, `mermaid_kit.architecture` |
| [Chart](#chart) | `Flowchart` |
| [Container](#container) | `Group` |
| [Nodes](#nodes) | `Node`, and one class per shape: [boxes](#boxes-and-processes), [storage](#data-and-storage), [documents](#documents), [flow control](#flow-control), [start and end](#start-and-end), [input, output and manual steps](#input-output-and-manual-steps), [annotations](#annotations) |
| [Edges](#edges) | `Edge`, and the methods `to`, `dotted` and `thick` on every node |
| [Styles](#styles) | `Line`, and `cls` / `styles` / `style()` for nodes |
| [Functions](#functions) | `write`, `html_page`, `lint`, `blocks`, `mmdc` |

### Chart

#### `Flowchart`

`Flowchart(direction="TD", *items, styles=None)`

- `direction` comes first. It is one of `TD`, `TB`, `BT`, `LR` or `RL`; anything else raises `ValueError`. That includes a `Node` passed by mistake in its place.
- `items` are `Node`, `Group` and `Edge` objects. They are added as `add(*items)` would add them.
- `styles` maps class names to CSS. Each pair works like a call to `style()`.

| Method | Returns | Does |
|---|---|---|
| `add(*items)` | `None` | Adds nodes, groups (with everything inside them) and edges. |
| `node(key, label=None, shape="box", cls=None)` | `Node` | Same as `add(Node(...))`, and returns the node. |
| `group(title)` | `Group` | Same as `add(Group(title))`, and returns the group. |
| `style(name, css)` | `None` | Adds `classDef name css`. Defining the same name again replaces its CSS. |
| `render()` | `str` | The mermaid text, starting `flowchart <direction>`. |
| `markdown()` | `str` | `render()` wrapped in a ```` ```mermaid ```` fence. |
| `html(title="Diagram")` | `str` | A standalone page that draws the chart in the browser. See [`html_page`](#html_page). |
| `save(path, background="white", scale=2, timeout=None)` | `Path` | Writes the chart in the format the suffix names. See [`write`](#write). |

**Adding items:**

- A `Node` or `Group` can belong to only one chart. Adding it a second time, to the same chart or another one, raises `ValueError`.
- When you add a group, everything inside it is added too, including nested groups and their edges.
- The edges in one `add` call, or one `Flowchart(...)` call, are drawn after all the nodes in that call. So an `Edge` can name a node that appears later in the same call.
- Any other object raises `TypeError`.

**`render()` writes the parts in this order:**

1. nodes and groups, in the order they were added, with each group's contents nested and indented inside it;
2. the edges, in the order they were drawn;
3. the `linkStyle` lines;
4. `class id cls` lines for styled [11.3 shapes](#mermaid-113-shapes);
5. the `classDef` lines.

### Container

#### `Group`

`Group(title, *items)`

A subgraph. Its `items` are `Node`, `Group` and `Edge` objects, so groups nest to any depth. Group ids are `g0`, `g1` and so on, in the order the groups join a chart.

| Method | Does |
|---|---|
| `add(*items)` | Adds items. If the group is already in a chart, they are registered with the chart at once. |
| `node(key, label=None, shape="box", cls=None)` | Same as `add(Node(...))`, and returns the node. |
| `group(title)` | Same as `add(Group(title))`, and returns the nested group. |

You can also use a group in a `with` block, as in `with chart.group("Edge") as g: g.node(...)`. The block only makes the scope easy to read: a group is drawn whether or not you use one.

A node inside a group still belongs to the chart, so an edge can connect nodes in any groups. Mermaid draws every edge at the top level, wherever the `Edge` was declared.

### Nodes

#### `Node`

`Node(key, label=None, shape=None, cls=None)`

| Argument | Meaning |
|---|---|
| `key` | The node's identity. Every character that is not a word character becomes `_` to make the mermaid id, so `web-app` becomes `web_app`. If a chart already has a node with the same id, adding this one raises `ValueError`. |
| `label` | The text shown on the node. Defaults to `key`. See [Labels](#labels). |
| `shape` | A shape name from the tables below. A missing shape means `box`, and an unknown one raises `ValueError`. |
| `cls` | A class name defined with `style()` or `styles`. See [Styles](#styles). |

- `Node.SHAPES` maps each shape name to its mermaid syntax.
- Mermaid keywords such as `end` or `graph` are not valid ids, and the kit does not guard against them. Give such a key a prefix, such as `n_`.
- Don't use `g0`, `g1` and so on as keys, because they clash with group ids.

#### Shape classes

Each shape has its own `Node` subclass that takes `(key, label=None, cls=None)`. So `Cylinder("db", "Orders")` is the same as `Node("db", "Orders", shape="cylinder")`. Use whichever reads better; both work anywhere a node does.

The tables group the shapes by what they are for:

- **Syntax** is what the class renders, with `id` and `label` standing in.
- **Meaning** is the flowchart meaning mermaid's docs give the shape. It's a convention, not a rule.
- **11.3** marks the shapes added in mermaid 11.3. They have [extra rules](#mermaid-113-shapes).
- **\*** marks shapes that mermaid draws without their label. The label is still written into the source.

##### Boxes and processes

| Class | `shape` | Syntax | Meaning | |
|---|---|---|---|---|
| `Box` | `box` | `id["label"]` | process; the default | |
| `Round` | `round` | `id("label")` | rounded rectangle, an event | |
| `Stadium` | `stadium` | `id(["label"])` | pill, a terminal point | |
| `Subroutine` | `subroutine` | `id[["label"]]` | subprocess | |
| `Asymmetric` | `asymmetric` | `id>"label"]` | flag notched on the left | |
| `NotchedRectangle` | `notched_rectangle` | `id@{ shape: notch-rect }` | card | 11.3 |
| `DividedRectangle` | `divided_rectangle` | `id@{ shape: div-rect }` | divided process | 11.3 |
| `LinedRectangle` | `lined_rectangle` | `id@{ shape: lin-rect }` | lined or shaded process | 11.3 |
| `StackedRectangle` | `stacked_rectangle` | `id@{ shape: st-rect }` | multiple processes | 11.3 |
| `TaggedRectangle` | `tagged_rectangle` | `id@{ shape: tag-rect }` | tagged process | 11.3 |

##### Data and storage

| Class | `shape` | Syntax | Meaning | |
|---|---|---|---|---|
| `Cylinder` | `cylinder` | `id[("label")]` | database, or a topic | |
| `HorizontalCylinder` | `horizontal_cylinder` | `id@{ shape: h-cyl }` | direct access storage | 11.3 |
| `LinedCylinder` | `lined_cylinder` | `id@{ shape: lin-cyl }` | disk storage | 11.3 |
| `BowTieRectangle` | `bow_tie_rectangle` | `id@{ shape: bow-rect }` | stored data | 11.3 |
| `WindowPane` | `window_pane` | `id@{ shape: win-pane }` | internal storage | 11.3 |

##### Documents

| Class | `shape` | Syntax | Meaning | |
|---|---|---|---|---|
| `Document` | `document` | `id@{ shape: doc }` | document | 11.3 |
| `LinedDocument` | `lined_document` | `id@{ shape: lin-doc }` | lined document | 11.3 |
| `StackedDocument` | `stacked_document` | `id@{ shape: docs }` | multiple documents | 11.3 |
| `TaggedDocument` | `tagged_document` | `id@{ shape: tag-doc }` | tagged document | 11.3 |
| `Flag` | `flag` | `id@{ shape: flag }` | paper tape | 11.3 |

##### Flow control

| Class | `shape` | Syntax | Meaning | |
|---|---|---|---|---|
| `Diamond` | `diamond` | `id{"label"}` | decision | |
| `Hexagon` | `hexagon` | `id{{"label"}}` | preparation or condition | |
| `NotchedPentagon` | `notched_pentagon` | `id@{ shape: notch-pent }` | loop limit | 11.3 |
| `Hourglass` | `hourglass` | `id@{ shape: hourglass }` | collate \* | 11.3 |
| `FilledRectangle` | `filled_rectangle` | `id@{ shape: fork }` | fork or join, a thick bar \* | 11.3 |
| `FilledCircle` | `filled_circle` | `id@{ shape: f-circ }` | junction \* | 11.3 |
| `LightningBolt` | `lightning_bolt` | `id@{ shape: bolt }` | communication link \* | 11.3 |
| `HalfRoundedRectangle` | `half_rounded_rectangle` | `id@{ shape: delay }` | delay | 11.3 |

##### Start and end

| Class | `shape` | Syntax | Meaning | |
|---|---|---|---|---|
| `Circle` | `circle` | `id(("label"))` | start | |
| `DoubleCircle` | `double_circle` | `id((("label")))` | stop | |
| `SmallCircle` | `small_circle` | `id@{ shape: sm-circ }` | start \* | 11.3 |
| `FramedCircle` | `framed_circle` | `id@{ shape: fr-circ }` | stop \* | 11.3 |
| `CrossedCircle` | `crossed_circle` | `id@{ shape: cross-circ }` | summary \* | 11.3 |

##### Input, output and manual steps

| Class | `shape` | Syntax | Meaning | |
|---|---|---|---|---|
| `Parallelogram` | `parallelogram` | `id[/"label"/]` | data input or output, leaning right | |
| `ParallelogramAlt` | `parallelogram_alt` | `id[\"label"\]` | data input or output, leaning left | |
| `Trapezoid` | `trapezoid` | `id[/"label"\]` | priority action, wide at the bottom | |
| `TrapezoidAlt` | `trapezoid_alt` | `id[\"label"/]` | manual operation, wide at the top | |
| `SlopedRectangle` | `sloped_rectangle` | `id@{ shape: sl-rect }` | manual input | 11.3 |
| `FlippedTriangle` | `flipped_triangle` | `id@{ shape: flip-tri }` | manual file | 11.3 |
| `Triangle` | `triangle` | `id@{ shape: tri }` | extract | 11.3 |
| `CurvedTrapezoid` | `curved_trapezoid` | `id@{ shape: curv-trap }` | display | 11.3 |

##### Annotations

| Class | `shape` | Syntax | Meaning | |
|---|---|---|---|---|
| `CurlyBrace` | `curly_brace` | `id@{ shape: brace }` | comment, brace on the left | 11.3 |
| `CurlyBraceRight` | `curly_brace_right` | `id@{ shape: brace-r }` | comment, brace on the right | 11.3 |
| `CurlyBraces` | `curly_braces` | `id@{ shape: braces }` | comment, braces on both sides | 11.3 |
| `TextBlock` | `text_block` | `id@{ shape: text }` | text with no border | 11.3 |

##### Mermaid 11.3 shapes

The 31 shapes marked 11.3 render as `id@{ shape: <name>, label: "label" }`.

- **Version:** they need mermaid 11.3 or later. The HTML page and the pinned mermaid-cli both use mermaid 12.4.1, so both draw them. Any other viewer, including GitHub's built-in renderer, draws them only if its mermaid is 11.3 or later. Check before using them in a diagram meant for GitHub, or stick to the classic shapes there.
- **Styling:** mermaid rejects `id@{ ... }:::cls`, so for these shapes `cls` becomes a separate `class id cls` line. You use `cls` exactly as for any other node.
- **Not included:** mermaid's `icon` and `image` nodes. They aren't shapes, and they take extra settings: an icon pack, an image URL, and a size and position.

#### Labels

Every label, whether on a node, an edge or a group title, goes through one check:

- `"` becomes `#quot;`.
- A `;` raises `ValueError`, because it ends a mermaid statement. Use a comma.
- A label that starts like a Markdown list item (`1. `, `1) `, `- `, `* ` or `+ `) raises `ValueError`. GitHub's renderer fails on these with "Unsupported markdown: list". Write `1 · x`.

A chart that builds without errors therefore also passes [`lint`](#lint).

### Edges

#### `Edge`

`Edge(a, b, label=None, line="solid", color=None, width=None)`

An arrow from `a` to `b`. It is drawn when you add it to a chart, either directly or inside a group.

- **`a` and `b`** are each a `Node` object or a node key. A key is looked up in the chart. A key the chart doesn't have raises `ValueError`, and so does a `Node` that belongs to another chart.
- **`label`** renders as `-->|"label"|`.
- **`line`** is a kind name (`solid`, `dotted` or `thick`) or a [`Line`](#line). Any other name raises `ValueError`.
- **`color` and `width`** override the style's own values. Together they become a `linkStyle <n> stroke:<color>,stroke-width:<width>` line, where `n` is the edge's position in the order the edges were drawn.
- A `thick` edge with a colour and no width gets `3px`. With neither a colour nor a width, an edge gets no `linkStyle` line.

#### Node methods: `to`, `dotted`, `thick`

Once a node is in a chart, these methods draw an arrow from it to `other` and return `other`, so calls chain along a path: `a.to(b).to(c)`. Calling them on a node that is not in a chart yet raises `ValueError`.

| Method | Arrow |
|---|---|
| `to(other, label=None, line="solid", color=None, width=None)` | `-->`, or the arrow for `line` |
| `dotted(other, label=None, color=None, width=None)` | `-.->` |
| `thick(other, label=None, color=None, width=None)` | `==>` |

The arguments mean the same as they do for `Edge`. `dotted()` and `thick()` take no `Line`, because each already fixes the kind. To use a style, pass it to `to()`.

### Styles

#### `Line`

`Line(kind="solid", color=None, width=None)`

A reusable edge style: a kind, a colour and a width bundled into one value. Define it once, then pass it as `line` to `Edge(...)` or `to()`:

```python
purple = Line("dotted", color="#7c3aed", width="3px")
a.to(b, "retry", purple).to(c, line=purple)
a.to(d, line=purple, width="1px")   # an explicit color or width overrides the style's
```

- An unknown kind raises `ValueError` when the `Line` is created, so a bad style fails where it is defined, not where it is used.
- A `Line` is frozen, so one style can be shared across charts safely.

#### Node classes

Nodes are styled with CSS classes. Define a class with `chart.style(name, css)` or `Flowchart(..., styles={name: css})`, then give a node `cls=name`.

- **Classic shapes** render the class inline, as `:::name`.
- **11.3 shapes** get a `class id name` line instead.

### Other diagram types

Each type follows the flowchart's rules:

- **Output:** a diagram has `render()`, `markdown()`, `html(title)` and `save(path, ...)`, all as on [`Flowchart`](#flowchart).
- **Keys:** a key becomes the mermaid id the same way, with each non-word character replaced by `_`. Pass `label` to show something else.
- **References:** an edge, message or relationship names each end by key or by object. An unknown key, a duplicate key, or an object from another diagram raises `ValueError`.
- **Order:** items in one `add()` or constructor call may refer to items that come later in the same call.
- **Text:** a `;` or a line break in any label or message raises `ValueError`, because either one ends the statement. Each type also refuses the characters that close its own delimiters; these are listed below.
- **Mistakes:** each one raises when you make it, with a message naming the fix.

#### Sequence: `mermaid_kit.sequence`

```python
from mermaid_kit.sequence import (Actor, Alt, Case, Loop, Message, Note, Participant,
                                  ParticipantGroup, Sequence)

d = Sequence(
    ParticipantGroup("Clients", Actor("user", "Customer"), Participant("web", "Web app")),
    Participant("api", "orders-api"),
    Message("user", "web", "Clicks buy"),
    Message("web", "api", "POST /orders", activate=True),
    Alt(Case("valid", Message("api", "web", "201", "reply")),
        Case("invalid", Message("api", "web", "422", "reply"))),
    Message("api", "api", "log", deactivate=True),
    Note(("web", "api"), "retries are idempotent"),
    autonumber=True)

# Step by step: participant() / actor(), then call(), reply() and send(), which chain
d = Sequence()
user, web, api = d.actor("user"), d.participant("web"), d.participant("api")
user.call(web, "buy").call(api, "POST /orders")
api.reply(web, "201")
```

| Class | Renders | Notes |
|---|---|---|
| `Sequence(*items, autonumber=False)` | `sequenceDiagram` | Draws participants first, in the order you add them, then everything else in order. |
| `Participant(key, label=None)` | `participant id as label` | A box. `call`, `reply` and `send` draw a `call`, `reply` and `async` message and return the receiver. |
| `Actor(key, label=None)` | `actor id as label` | A stick figure, for a person. |
| `ParticipantGroup(label, *participants, color=None)` | `box color label ... end` | Holds only participants. `color` is a CSS name or `rgb(...)`; without one it is `transparent`. |
| `Message(a, b, text, arrow="call", activate=False, deactivate=False)` | `a->>b: text` | `arrow` is one of the arrows below. |
| `Note(over, text, side="over")` | `Note over a,b: text` | `over` is a participant, or a tuple of two. `side` is `over`, `left` or `right`; `left` and `right` take one participant. |
| `Loop`, `Opt`, `Break` `(label, *items)` | `loop label ... end` | A block of messages that repeat, happen only sometimes, or end the sequence. |
| `Highlight(color, *items)` | `rect rgb(...) ... end` | A colored background. `color` is `rgb(...)` or `rgba(...)`. |
| `Alt`, `Par`, `Critical` `(*cases)` | `alt a ... else b ... end` | Each takes `Case(label, *items)` items. The first case opens the block, and each later one is an `else` (Alt), `and` (Par) or `option` (Critical). |

The `arrow` names:

| `arrow` | Renders | Meaning |
|---|---|---|
| `call` | `->>` | A request. |
| `reply` | `-->>` | A response. |
| `async` | `-)` | A message nothing waits for. |
| `async_reply` | `--)` | A dotted async message. |
| `lost` | `-x` | A message that never arrives. |
| `lost_reply` | `--x` | A dotted lost message. |
| `line` | `->` | A solid line with no head. |
| `dotted_line` | `-->` | A dotted line with no head. |

**Activation bars:** `activate=True` starts the receiver's bar, and `deactivate=True` ends the sender's. The builder counts bars in order, the way mermaid does, straight across `Alt` branches. A message that deactivates a participant with no open bar therefore raises `ValueError`. Mermaid would refuse that diagram too, so deactivate once, after the branches.

#### State: `mermaid_kit.state`

```python
from mermaid_kit.state import END, START, Choice, Composite, Note, State, StateDiagram, Transition

d = StateDiagram(
    State("queued", "Queued"),
    Composite("sending", State("handoff"), Transition(START, "handoff"), Transition("handoff", END),
              label="Sending"),
    Choice("result"), State("delivered", cls="good"), State("failed"),
    Transition(START, "queued"), Transition("queued", "sending", "dispatch"),
    Transition("sending", "result"), Transition("result", "delivered", "receipt"),
    Transition("result", "failed", "bounce"), Transition("delivered", END),
    Note("failed", "retried 3 times first"),
    direction="LR", styles={"good": "fill:#d3f9d8"})

# Step by step: state() / composite(), then to(), which chains
d = StateDiagram()
inner = d.composite("inner")
d.state("a").to(inner.state("b"), "in").to(inner.state("c")).to(END)
```

| Class | Renders | Notes |
|---|---|---|
| `StateDiagram(*items, direction=None, styles=None)` | `stateDiagram-v2` | `direction` is `TB`, `BT`, `LR` or `RL`; without one, mermaid lays it out top to bottom. `styles` and `style(name, css)` define classes, as for flowcharts. |
| `State(key, label=None, cls=None)` | `state "label" as id` | A label can't contain `"`. `cls` becomes a `class id cls` line. |
| `Composite(key, *items, label=None, cls=None)` | `state id { ... }` | A state that holds states, transitions and notes. It has `add`, `state` and `composite`, like the diagram. |
| `Choice(key)`, `Fork(key)`, `Join(key)` | `state id <<choice>>` | A choice is a diamond where the path splits on a condition. A fork is a bar where one path becomes parallel paths, and a join is a bar where they meet again. |
| `Transition(a, b, label=None)` | `a --> b: label` | Either end may be `START` or `END`. Both are `[*]`, meaning the start or end of the diagram, or of the composite the transition is in. |
| `Note(state, text, side="right")` | `note right of id: text` | `side` is `left` or `right`. |

**Where `to()` puts a transition:** inside the composite both states share, or inside the state's own composite when the target is `END`. Otherwise it goes at the top level. `START` is a plain string with no `to()`, so add `Transition(START, x)` for a start transition.

#### Entity relationship: `mermaid_kit.er`

```python
from mermaid_kit.er import Column, ERDiagram, Entity, Relationship

d = ERDiagram(
    Entity("customer", Column("id", "uuid", "PK"), Column("email", "varchar(255)", "UK", comment="lowercased")),
    Entity("order", Column("id", "uuid", "PK"), Column("customer_id", "uuid", "FK")),
    Entity("order-item", Column("order_id", "uuid", "PK", "FK"), Column("sku", "string", "PK")),
    Relationship("customer", "order", "places"),
    Relationship("order", "order-item", "contains", "one", "one_or_more"),
    direction="LR")

# Step by step: entity(), then to(), which chains
d = ERDiagram()
d.entity("customer").to(d.entity("order"), "places")
```

| Class | Renders | Notes |
|---|---|---|
| `ERDiagram(*items, direction=None)` | `erDiagram` | `direction` as for state diagrams. Entities render first, then relationships. |
| `Entity(key, *columns, label=None)` | `id["label"] { ... }` | Holds only columns. A label can't contain `"`. |
| `Column(name, type, *keys, comment=None)` | `type name PK, FK "comment"` | `keys` are `PK`, `FK` or `UK`. The type and the name start with a letter or `_` and have no spaces. A type may hold `()`, `[]` and commas, as in `varchar(255)`, `decimal(10,2)` or `string[]`. A comment can't contain `"`. |
| `Relationship(a, b, label="", a_count="one", b_count="zero_or_more", identifying=True)` | `a \|\|--o{ b : "label"` | `a_count` is how many `a`'s take part, and `b_count` how many `b`'s: `zero_or_one`, `one`, `zero_or_more` or `one_or_more`. The default is one-to-many. `identifying=False` draws a dashed line, for a `b` that exists without its `a`. |

#### Architecture: `mermaid_kit.architecture`

Mermaid's `architecture-beta`: services with icons, in groups, joined by edges that leave and enter a chosen side of each.

```python
from mermaid_kit.architecture import Architecture, Edge, Group, Junction, Service

d = Architecture(
    Service("web", "Web app", icon="internet"),
    Group("Orders",
          Service("api", "orders-api"),
          Group("Data", Service("db", "Orders DB", icon="database"), icon="disk")),
    Service("mailer", "Mailer"),
    Edge("web", "api", label="POST /orders"),
    Edge("api", "db", "BT"),
    Edge("api", "mailer", label="email", a_group=True))

# Step by step: service() / junction() / group(), then to(), which chains
d = Architecture()
with d.group("Edge", icon="internet") as edge:
    cdn = edge.service("cdn")
cdn.to(d.service("api"), label="proxies")
```

| Class | Renders | Notes |
|---|---|---|
| `Architecture(*items)` | `architecture-beta` | Draws services, junctions and groups in order, then edges. |
| `Service(key, label=None, icon="server")` | `service id(icon)[label] in g0` | See the icon notes below. A label can't contain `[` or `]`. |
| `Junction(key)` | `junction id` | A dot where edges meet and split. |
| `Group(title, *items, icon="cloud")` | `group g0(icon)[title]` | Holds services, junctions, groups and edges. Like a flowchart group it has `add`, `service`, `junction` and `group`, and works as a context manager. Group ids are `g0`, `g1` and so on. |
| `Edge(a, b, sides="RL", label=None, arrow="to", a_group=False, b_group=False)` | `a:R -[label]-> L:b` | See the edge notes below. |

- **Icons:** mermaid builds in `cloud`, `database`, `disk`, `internet` and `server`. Any other icon, such as `logos:aws-lambda`, needs that icon pack registered in the renderer, or it draws as a placeholder.
- **`sides`:** two letters from `L`, `R`, `T` and `B`: the side the edge leaves `a` from, then the side it enters `b` on.
- **`arrow`:** `to` (the head at `b`), `from`, `both` or `none`.
- **`a_group` and `b_group`:** start or end the edge at the border of that end's group. The end must be in a group.
- **One edge per direction:** mermaid allows only one edge from `a` to `b`, so a second raises `ValueError`. One from `b` back to `a` is fine.

**Layout:** mermaid marks this diagram type as beta, and its layout is rough. Choose sides that match the flow you want, such as `RL` for left to right and `BT` for top to bottom. Mismatched sides can pull a service into a group it isn't in. Labels on vertical edges are drawn one letter per line, so put labels on horizontal edges.

### Functions

These work on any mermaid text, including sequence diagrams and other types the builder doesn't make.

#### `write`

`write(text, path, background="white", scale=2, timeout=None) -> Path`

Writes mermaid text to `path`, in the format its suffix names. `Flowchart.save()` calls it with `render()`. Any other suffix raises `ValueError`.

| Suffix | Writes | Needs |
|---|---|---|
| `.mmd` | the mermaid text | nothing |
| `.md` | a fenced mermaid block, which GitHub draws inline | nothing |
| `.html` | [`html_page`](#html_page) with the file name as its title | a browser, which fetches mermaid.js from the CDN |
| `.svg`, `.png`, `.pdf` | an image rendered by the mermaid CLI | the mermaid CLI, [installed separately](#install) |

Prefer text and HTML, which need nothing installed. Use an image format only when a real image file is required. Mermaid can only lay out a diagram in a browser, because it measures text to size boxes. That's why a real SVG needs the CLI and its headless Chromium, while the HTML page needs only the browser you open it in.

**Image options:**

- `background` is any CSS colour or `transparent`.
- `scale` is the device scale factor, which sets the PNG resolution.
- `timeout` is in seconds. Without it, the limit is `$MERMAID_RENDER_TIMEOUT`, or else 180.

`write` raises `RuntimeError` in three cases:

- the CLI is missing, with a message naming the install command;
- the CLI fails, with the CLI's error output;
- the CLI runs past the timeout.

Each render takes about 1 second with mermaid-cli 12.2.0. Most of that is starting Chromium, so diagram size barely matters.

#### `html_page`

`html_page(text, title="Diagram") -> str`

A standalone page that draws the diagram. Every diagram's `html()` calls it with `render()`.

- **How it draws:** the text sits in a `<pre class="mermaid">` block, HTML-escaped. mermaid.js, pinned to `mermaid@12.4.1` on jsDelivr, draws it when the page loads. That is the version the pinned mermaid-cli bundles, so pages and images draw the same syntax.
- **Styling:** it follows the viewer's light or dark mode, and it uses mermaid's `strict` security level.
- **Offline:** viewing it needs internet access for the CDN. There is no local copy of mermaid.js.

#### `lint`

`lint(text) -> list[tuple[int, str]]`

Problems in mermaid text, as `(line, message)` pairs. The rules match the [label checks](#labels) the builder makes, so they matter most for mermaid written by hand.

- **`;`** is flagged as a statement separator. A `;` that ends a mermaid entity, such as `#quot;` or `#35;`, is not.
- **Labels that start like a Markdown list item** are flagged, in flowcharts only. This covers both `label: "..."` in the 11.3 syntax and the classic bracket forms.

#### `blocks`

`blocks(markdown) -> list[tuple[int, str]]`

Each mermaid block in a Markdown document, as `(line number of its first line, text)`. `mermaid-kit check` uses it with `lint` and adds each block's offset, so the line numbers it reports point into the `.md` file.

#### `mmdc`

`mmdc() -> list[str]`

The command that runs the mermaid CLI. It checks three places, in order:

1. `$MMDC`, if it is set: an explicit override;
2. the [`mermaid-kit setup`](#mermaid-kit-setup) install, as `[<node>, <mmdc>]` from its `install.json`;
3. `mmdc` on `PATH`.

If none exists, it raises `RuntimeError` saying to run `mermaid-kit setup`. The CLI is a [requirement](#requirements), so there is no `npx` fallback: one would quietly download about 1.3 GB on first use. `mermaid-kit check --parse` calls `mmdc()` first, so a missing CLI stops the run once, with exit code 2, rather than failing on every diagram.

## Tests

```bash
uv sync
.venv/bin/python -m pytest -q
```

The suite needs no Node:

- **Images:** the image and `--parse` tests use `tests/fake_mmdc.py`, a stand-in for the CLI. It writes minimal svg, png or pdf files, fails on input containing `BAD`, and sleeps on `SLOW` to exercise the timeout.
- **Text and HTML:** these tests point `MMDC` at a path that doesn't exist, to prove those formats never call the CLI.

To check against the real CLI by hand, run `mermaid-kit check --parse` on a few diagrams and `mermaid-kit render x.mmd x.svg`.
