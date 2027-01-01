# Native diagrams

This package parses and lays out subsets of 35 Mermaid families in Blood 0.0.29.
It uses Pele 1.8.0 as the reference. See [NOTICES](NOTICES) for the license.
Blood's mermaid package supplies the scene types, text measurement interface,
palette and headless SVG exporter. No parser or layout call goes to that package.

## Graph placement

Flowcharts, classes, states, ER, C4, requirements and architecture diagrams
use the same graph engine.
[Compound layout](compound.blood) assigns each edge to the smallest container
covering its endpoints. It sizes nested containers before their parents.
Each container respects its direction. The outer pass converts local boxes
and paths into page coordinates.

[Rank assignment](layered.blood) uses iterative depth-first cycle breaking,
longest paths and a reverse pass that moves sources closer to their neighbors.
Odd ranks reserve space for labels. Long routes also occupy slots through
intermediate node ranks. Four median and adjacent-swap passes reorder the ranks.
A final swap pass counts crossings on both faces. Six alternating passes
align vertices to neighbor medians and pool overlapping blocks.
Return slots affect rank cost and ordering. Forward neighbors take priority
during alignment. A chain with one vertex per rank skips both sweeps. This is a local compaction heuristic inspired by [Brandes and Köpf](https://d-nb.info/1104942232/34)
and the [directed graph drawing paper](https://emden.github.io/_pages/Documentation/TSE93.pdf).
It does not implement the full four-way Brandes and Köpf procedure.
[Routing](routes.blood) draws quadratic bends between ranks, reserves intermediate slots for return
edges and leaves a gap for measured edge text when a label cannot sit beside a
single straight connection. Self-loops reserve space on the far side of
the node. The rank alignment uses the center of the box. The solver tests a direct
line across continuous runs in flowcharts and C4 before accepting bends.
It preserves ports and label gaps.
The renderer can try both directions for graphs without a specified
direction. It compares the footprint in a 3:2 panel when a drawing gets wide or tall. It also
packs loose boxes into rows.

[The route solver](solver.blood) indexes the occupied rectangles and strokes
in strips 96 points wide. It tests both halves of a proposed bend before
accepting it. When a box blocks the path, it tries straight runs with two
turns on either axis. A failed search returns a line number and an error.
The reader then shows the source. The search has a budget of 400,000 strip
entries and comparisons. The input and intermediate layout caps still apply.
These bounds do not constitute a wall clock deadline.

Git places commits in time order on branch rows or columns. It keeps
multiple tags and permits the same commit label on different branches.
A cherry-pick needs an unambiguous source. Mind maps assign the tallest
remaining subtree to the shorter side, then draw siblings in source order.
Strokes get thinner with depth. Block grids preserve authored cells.
The rank passes can reorder siblings, which would violate time and grid
order. A single rank direction also loses the two sides of the mind map.
These three layouts still use the same collision solver. Architecture
uses the graph engine's group partition and a grid inside each group.
The grid solves the horizontal and vertical port constraints separately.
It can drop row or column alignment when the constraints conflict.
Sequences keep their own layout and use its collision checks on message
strokes and labels. The independent Python checker reads the resulting
geometry and Pele SVG. It also checks normal arrow positions and flowchart
group membership against Pele's parsed declarations when available.

## Calling the package

Call `diagram.draw(bytes, style)` for UTF-8 with a fixed text measure.
Call `diagram.render(source, style, measure)` with a `mermaid.TextMeasure` for
host fonts. Supply a `mermaid.Style.light()` or `mermaid.Style.dark()` palette
and adjust its fields before rendering. Coordinates and font sizes use points.

The reader opens a diagram in the picture viewer. Click the diagram, then
use + or - to zoom, scroll to pan, and press 0 to fit. Copy SVG uses
`diagram.svg`, which emits a static fragment with a namespace and viewBox.
The fragment has no IDs or external references. Copy Picture sends PNG
data to the pasteboard. Copy Source also works after a layout error.
Printing fits a standalone diagram on its sheet and omits the controls.
Unsupported diagrams print as source. HTML includes static SVG beside the source.

Use `Drawing.kind` for dispatch. The shared `scene` stores flat fills, triangles,
strokes and text runs. Its own kind field has only the four Blood variants.
Use the drawing's kind for the other families. The page spike shows the paint order.
For a vertical XY title, rotate the run at `Drawing.vertical_label` by minus
90 degrees around the center of its box. The probe does this when exporting
SVG. The existing page spike does not handle rotation. The scene has no page
frame. No code in the library imports UI or macOS libraries. The judge calls
the installed copy of Pele in a separate process.

`items` holds node names, edge endpoints, chart values and inert link and config
statements. `labels[i]` gives the source range for `scene.labels[i].text`.
Offsets count UTF-8 bytes and exclude the end. Lines start at one. Flowchart
tokens retain source offsets, including those for chained arrows and their
labels. Sequences and charts keep statement ranges. Class, ER and state
record declaration and relation sites during parsing. The old word index
is gone. Some ranges still identify a whole statement. Repeated members
with identical text can share a site, and generated runs can use the header.
`title` and `description` carry accessibility metadata. On error, inspect
`line` and `error`. Show the source and error together. The parser can retain
nodes for diagnostics. A failed drawing has no paint operations and
`diagram.svg` returns an empty string.

The input cap is 262144 bytes, 8192 lines, 16384 bytes per line and 4096
nonempty statement rows. Graphs allow 600 nodes and 1500 edges. The layout allows
14000 intermediate slots, eight levels of authored nesting and 4096 bytes
per node label. XY allows 1500 values.
Quadrant charts allow 600 points and Gantt allows 600 rows. The quadrant
placement search is quadratic within its cap. The timing tests cover chains,
which do not establish complexity for dense or adversarial graphs.

## Coverage

The tests cover the diagram families in [RESULT.md](RESULT.md).
The package does not meet the replacement criteria. Remaining work includes
the full set of extended shape outlines, compound styles, inline font changes,
routing across container boundaries, some arrow variants
and calendar conventions. Gantt handles ISO dates, years, clock times,
durations, exclusions, inclusions, dependency dates, milestones and vertical
markers. Its calendar
loop has a 50000-day work budget. Some point and relation label searches scan
earlier labels and have quadratic worst cases within the caps.

Journey keeps each original integer score. It plots scores outside 1 to 5
at the nearest endpoint and labels the adjustment beside the step. Block grids default to automatic columns. Each nested grid
can set its own column count. Spaces and spans occupy grid slots.
C4 accepts context, container, component, deployment and dynamic headers.
It supports named boundaries, deployment nodes, dotted aliases, forward
references, Rel, Rel_Back, BiRel, RelIndex and directional Rel suffixes. These suffixes preserve the relationship
direction. They do not force a specific side of a box. The [style inventory](#author-styling-and-layout) lists supported updates.
Architecture supports junctions, mixed axes, captions between dashes,
group endpoints, row and column hints within one group and local symbols.
Unknown architecture icons get a local placeholder and their name. The renderer never loads an icon pack. Layered and Dagre architecture requests rank services by graph depth and retain the declared ports.
Requirements support forward references, directions, class styles and
properties. Radar accepts three to eight axes, up to 32 curves in axis
order and a positive maximum. Treemap accepts quoted positive leaves
with up to eight levels of named groups.

### Additional syntax

The [tests](outline_tests.blood) give small inputs and check labels and
refusals. These are narrow subsets. Unsupported statements should show
the source. A family count alone says little about document coverage.

| Header | Accepted input |
| --- | --- |
| json | One object with one scalar property per line, up to 32768 bytes |
| yaml | Indented plain mappings without aliases, tags or imports |
| treeView-beta | Indented names, tree branches, descriptions and highlighted rows |
| ishikawa, ishikawa-beta | An effect and its causes. When they share the same indentation, details can nest. |
| info | The header and optional showInfo identify the local renderer |
| usecase-beta | Actors, named use cases and plain associations |
| agentflow-beta | Named steps, common shapes, groups and collapsed groups |
| swimlane-beta | Nested subgraphs, shapes and chained links |
| eventmodeling | Numbered tf frames, data blocks and rf references to earlier frames |
| venn-beta | Two or three equal sets, or two sized sets without an intersection |
| cynefin-beta | Named domains, quoted items and a list of transitions |
| wardley-beta | Anchors, components with coordinates and dependencies |
| railroad-beta, railroad-ebnf-beta, railroad-peg-beta, railroad-abnf-beta | Sequences, grouped choices, optional paths and repetitions |

The [mapping tests](data_tests.blood) also cover unsupported headers and
resource syntax. ZenUML and c4-beta return an error with the source line.

The page adapter maps literal label runs to source for selection and search.
It passes the authored accessibility description to the picture when available.

## Local reader checks

The 60 original examples in [night.py](night.py) are development data.
The geometry check reports the 720 by 480 panel result even for tall
figures that scroll vertically. The separate regression check rejects
unreadable width, failed drawings, and geometry faults other than a
height-only fit failure on tall figures.

Build the release probe in this directory, then run the following in the
Mac queue. The reader proof expects a fresh headless app build.

```sh
python3 -B night.py prepare
.run/native .run/sheet-*.mmd
uv run --offline --python "$HOME/.local/bin/python3.12" --with shapely --with svg.path --with pillow python -B night.py verify
python3 -B night_pages.py revised "../../build/SimpleMD Blood.app/Contents/MacOS/simplemd-blood"
```

For the paired checks, save the baseline app as `blood/build/before` and
its probe as `.run/before` before rebuilding. Run `night_timing.py` from
`blood`. After freezing the renderer, use the same offline Python environment
as the geometry check to run [night_replay.py](night_replay.py) once in
this package. It uses the existing split manifest, checks file digests,
and never regenerates rival drawings. Its output directory must be new.

## Author styling and layout

I checked the [syntax pages at the fixture revision](https://github.com/mermaid-js/mermaid/tree/ef22d26f0e006097633e95145c004f625708b6da/packages/docs/syntax)
and the [generated grammars](https://github.com/mermaid-js/mermaid/tree/ef22d26f0e006097633e95145c004f625708b6da/v13/docs/syntax).
The tables describe the 35 families this package recognizes. They group
related settings by what they change. They do not certify every property,
combination of settings or version of Mermaid.

“Honored” means the native scene uses the value for the stated subset.
“Not honored” includes values that produce a source fallback and values
the parser keeps without applying. “Not wanted” records deliberate reader
choices. A source that requests an omitted visual effect loses credit in
the [fixture audit](fidelity.tsv), even when the omission is intentional.

| Statement or option | Status | Scope and reason |
| --- | --- | --- |
| `style`, `classDef`, `class`, `:::`, class diagram `cssClass` | Honored in part | Flowchart, class, ER, state, block and requirement nodes accept fills, strokes, widths, text color and bold weight. Direct paint takes priority. Groups accept a subset of the same colors. Selectors, inheritance, combined classes and inline typography are incomplete. |
| `fill`, `stroke`, `color`, `border`, `stroke-width`, `font-weight`, `stroke-dasharray` | Honored in part | RGB, named and hex colors, simple solid borders, numeric widths, bold and a fixed dash pattern on box outlines. Arbitrary dash patterns and custom shape outlines are incomplete. |
| `linkStyle` with zero-based indexes or `default` | Honored in part | Graph lines, normal arrowheads and captions use stroke, width, dash and text colors. Curve interpolation, edge classes and CSS cascades are incomplete. |
| `themeVariables` | Honored in part | Simple hex and named values for primaryColor, mainBkg, primaryBorderColor, nodeBorder, primaryTextColor, textColor, lineColor, clusterBkg and clusterBorder affect elements using those palette entries. Nested groups use a separate tint. On dark pages, the page color takes precedence over a diagram background. Light pages accept background overrides. Sequence notes use secondary colors. Groups use tertiary colors. Series and family-specific variables remain incomplete. |
| `fontSize`, `nodeSpacing`, `rankSpacing` | Honored in part | Bounded numeric inputs with optional px suffix. Minimum gaps, dense layouts and family-specific measurements can override them. |
| `theme`, `look`, `handDrawnSeed` | Honored in part | Front matter and init directives select default, dark, neutral, forest or base. The reader supplies its own colors by default. Dark pages use dark variants or the page palette. Neo, Redux and the colored variants have separate approximate palettes. Hand-drawn strokes keep their endpoints and use a repeatable seed. |
| `fontFamily`, `themeCSS`, `htmlLabels: true` | Not wanted | Ignored, and the diagram still draws. The page sets the appearance and font. The painter draws text and paths. It cannot apply a browser stylesheet, load a font or host HTML. |
| `layout`, `defaultRenderer`, ELK, Dagre, grid placements, gaps, stacking, line hops, alignment, corner radius and layout seeds | Not honored | The engine has its own placement algorithms. Explicit directions work where listed below. The engine does not reproduce other layout engines. |
| `useMaxWidth`, viewport height and responsive scaling | Not wanted | The reader owns zoom and horizontal scrolling. The fit test measures a separate 720 by 480 point panel. |
| `click`, callbacks, links, HTML, remote images, icon packs, external CSS classes, animations, `securityLevel` | Not wanted | Document content cannot execute or load resources. Some link targets produce underlines. Static export does not play animations. |
| `title`, `accTitle`, `accDescr`, frontmatter, `%%{init}%%` | Honored in part | Titles depend on the family. Accessibility fields are metadata. The parser recognizes selected keys, without a general YAML, JSON or CSS interpreter. |

The renderer chooses contrasting text for automatic graph labels. An
explicit text color can override the choice. A color identical to its
background still gets a fallback. Diagram colors, alpha blending, font
substitution and display scale need separate checks in the reader.

| Family | Honored | Not honored or limited |
| --- | --- | --- |
| Flowchart | Direction, subgraphs, common shapes, named shape approximations, edge IDs, labels, lengths, line styles, classes, links and bold or italic spans in quoted Markdown | Some outlines use simpler geometry. Icons and labeled images keep text only. Unknown shapes and unlabeled images return a line error. Per-edge curves, collapsed views and animation are absent. |
| State | Direction, nested states and regions, left and right notes, forks, choices, joins, classes, plain embedded flow connections and collapsed blocks | Arbitrary embedded diagrams, curve selection, region-specific colors and configurable wrappingWidth |
| Class | Nested namespaces, notes and attached notes, multiline names, members, direction, local CSS classes, multiplicities, solid and dotted relations, inheritance, diamonds, arrows and lollipops | External selectors, hideEmptyMembersBox and some overlapping self-relations |
| ER | Direction, subgraphs, aliases, relationship labels, entity classes, style and column layout. Both ends accept symbolic marks, numbers and word aliases. The optional connector uses a dotted line. | Custom cell typography and Markdown |
| Requirement | Direction, default class, inline and separate class assignments, style, property columns | Per-property CSS, multiple style cascades and configurable dimensions |
| C4 | UpdateElementStyle bgColor, borderColor and fontColor. UpdateRelStyle lineColor and textColor. External nodes have dashed outlines. UpdateLayoutConfig c4ShapeInRow and c4BoundaryInRow set limits for loose rows. | Connected graphs use ranks instead of fixed row counts. Rel direction suffixes do not choose ports. The route moves its gap with the label. A limited offset records the actual displacement on an unapplied item. Local sprites include user, browser, terminal and component. Tags and links stay inert. |
| Architecture | Local symbols, text icons, side ports, group endpoints, sibling row and column alignment, junctions, edge captions, service icon size, group padding and orthogonal bends | Cross-group alignment depends on compatible links. Force parameters randomize, seed, edgeElasticity, idealEdgeLengthMultiplier, nodeSeparation and numIter are not implemented. |
| Git | LR, TB and BT, branch order, mainBranchName, showBranches, showCommitLabel, parallelCommits, IDs, msg captions, multiple tags, highlights, reverse marks and cherry picks | rotateCommitLabel, mainBranchOrder, nodeRadius, legacy spacing and branch palette variables. Labels remain horizontal. |
| Sequence | Participant boxes, aliases, types, creation and destruction, frame and divider labels, par_over, loops, notes, activations, autonumber, highlights, colors, alignment, inline wrap, margins, half arrows and connection rings. Link statements appear as inert text below the participants. | Spacing, mirror placement, global wrapping and interactive menus |
| Mind map | Indentation, common topic outlines, quoted markup, one-sided tidy trees and selected local symbols | Icon packs, topic CSS classes, depth palettes and padding |
| Block | Automatic and numbered columns, multiple cells per line, spaces, spans, nested and titled grids, common shapes, styles, directional block arrows and labeled connections | Repeated declarations, self-links, oversized spans and routes that cannot clear other cells |
| Gantt | Dates, durations, sections, milestones, dependencies, inclusions, exclusions, weekend selection, compact rows, tick intervals, common axis format codes and vertical markers | Some calendar formats, locale rules, custom CSS, marker styling and theme controls |
| Journey | Section order, scores and people | Actor colors, custom dimensions, margins and task text placement |
| Timeline | Horizontal LR and vertical TD or TB, sections, periods and event order | Custom colors, per-period color rotation and padding |
| Pie | Title and showData | legendPosition, donutHole, highlightSlice, textPosition and custom slice colors |
| XY | Multiple named bars and lines, legends, horizontal orientation, chartOrientation, width hint, ranges, showTitle, showLabel and showDataLabel subsets | Custom series colors, plot area, legend and axis style, tick size, rotation, individual data labels and explicit heights |
| Quadrant | Axis and quadrant names, coordinates, point classes, inline radius, color, stroke width and stroke color | Label offsets and canvas configuration |
| Radar | Axes, curves, maximum, ticks, circular graticule and visible legend | Other graticules, scale factors, curve tension, strokes, opacity, fonts, legend placement and margins |
| Treemap | Nested group headings, totals and proportional areas. The canvas grows to fit small labels. | Extreme weight ratios, custom class colors, format strings and padding |
| Sankey | Weighted flows, bypasses below intermediate stages and optional totals | linkColor, nodeAlignment, labelStyle, node colors, dimensions, value format and spacing |
| Packet | Contiguous 32-bit rows, inclusive ranges, relative +N lengths and multiline field labels | Configurable bit order, row length, numbering, block colors and font settings |
| Kanban | Column and card order, assigned names, tickets and priorities on cards | Priority colors, active ticket links, alternate card shapes and column width |
| Tree view | Indentation, title, descriptions and highlight | Other classes, icon maps, icon overrides, line and label settings |
| Ishikawa | Causes at the same indentation as the effect can have nested details | Custom spacing and colors |
| Info | Local renderer identification | Upstream runtime information does not describe this app. |
| Use case | Actors, named cases and basic associations | Per-element colors, edge IDs, styles, animation and length |
| Agent flow | Grouped steps, labels, decisions and directed connections | Other shapes, layout algorithms, curves, theme keys, connector metadata and animation |
| Swimlane | Aligned bands, handoffs and chained steps | Complex nesting, handoff decorations and styling |
| Event modeling | Numbered frames, data and references | Swimlane layout and custom frame styles |
| Venn | Two or three equal sets and labeled overlaps. Two disjoint sets can specify sizes. | Weighted intersections and more than three sets |
| Cynefin | Named domains, quoted items and a list of transitions | Domain fills, dimensions, descriptions, boundary and arrow styling, seed and typography |
| Wardley | Anchors, component positions, pipelines and dependencies | Stage widths, dual labels, label offsets, evolution and custom canvas size |
| Railroad | Named constructors, EBNF and PEG sequences, grouped choices and loops, ABNF numeric terminals and simple repeats | Bounded ABNF repeats, ungrouped EBNF choices, escape sequences and custom symbols |

## Content checks

[The development set](content.txt) has 60 sources. Each line lists required
words before the first pipe. The rest of the line is Mermaid with escaped
newlines. [The checker](content.py) tests those words and the geometry
of each drawing. It also checks six ER relations, compact Gantt rows,
timeline directives and point diameters. These checks cannot prove that
every shape or label matches the source. [The second set](withheld.txt)
has 30 different sources. Run either set inside the Mac queue with the
release probe and the Python environment from the offline replay below.
Use `python -B content.py content .run/native` or replace `content`
with `withheld`. A repeat is a replay.

## Reproducing the checks

Run in this directory with Blood 0.0.29 and the shared old app installed.
The two sources.py commands download the frozen upstream split from
raw.githubusercontent.com. The original held files are now work data. The [fresh set](fresh.tsv) was scored once and is retired.
The downloaded sources, executables and temporary outputs stay in `.run`.
Use a fresh directory for a new split. [Repository sources](repositories.tsv)
give the group, diagram type, repository, license, pinned URL, zero-based
fence number and SHA-256 of the extracted bytes. [The extractor](external.py)
verifies the digest and does not execute downloaded content.

```sh
python3 sources.py work
python3 cases.py work real
../../bloodw check
../../bloodw lint
../../bloodw test -k 'diagram.'
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 210 -- bash qualify.sh
python3 sources.py held
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 150 -- bash compare.sh
```

The judge writes detailed work results in `.run` and compares static SVG
against the probe's strokes with Shapely, svg.path and Pillow. Run the checks
with `uv run --python 3.12 --with shapely --with svg.path --with pillow python geometry_tests.py`.
The gallery writes both sizes of each sheet in `.run`. The gallery IDs above
800 refer to generated examples in [cases.py](cases.py).

The probe also accepts `--damage` followed by paths to the input files.
Run it in the Mac queue. It alternates 150,000 random byte cuts with
150,000 swaps and cycles through all seeds. The geometry checker measures
the continuous shaft at each normal graph arrow against its eight-point
head. It matches nearby stroke ends by distance. Dense bundles can hide a
short shaft if another line ends at the same distance.

The comparison uses Bun only to call installed Pele 1.8.0. The headless sheet
builder uses resvg-py and Pillow through uv. See [results](RESULT.md).


Run the comparison commands below inside the Mac queue after building the
release probe. The public trial guard refuses a second run in the same
directory. Keep the anonymous sheets and their key separate until you
have written the choices. The second batch excludes the first batch's
paths. The two batches use development drawings, separate from the
[public trial](round.tsv).

```sh
bash trial.sh .run/native round
uv run --python "$HOME/.local/bin/python3.12" beauty.py round
python3 -B edits.py .run/native
python3 -B words.py work real trial round
uv run --python "$HOME/.local/bin/python3.12" blind.py first .run/native
```

The anonymous sheet command needs probe and oracle results for work, real
and trial in the same directory. Run it with `second` for the next batch.
The committed choices refer to the original keys. A new shuffle needs a
new set of choices.


## Third public trial

The [trial](third.tsv) and [additional families](sample.tsv) use Mermaid
fixtures at the revision in [sources.py](sources.py). Each row records the
family, upstream path and digest. Prepare the offline inputs in this
directory before running the probe. The test scripts alone use the network.

```sh
mkdir -p .run/pub
rev=$(python3 -B -c 'import sources; print(sources.rev)')
curl -fsSL "https://codeload.github.com/mermaid-js/mermaid/tar.gz/$rev" -o .run/m.tgz
tar -xzf .run/m.tgz -C .run/pub --strip-components 1 --include '*.mmd'
python3 -B public.py sample
```

The selection used files outside [sources.txt](sources.txt). It excluded
hashes in the repository splits and whitespace-normalized duplicates in
work, held, real, trial and round. Run the following commands inside the
Mac queue with the release probe and earlier development results available.

```sh
py="$HOME/.local/bin/python3.12"
.run/native .run/sample-*.mmd
bun oracle.mjs .run/sample-*.mmd
uv run --python "$py" judge.py sample
uv run --python "$py" blind.py third .run/native
bash trial.sh .run/native third
uv run --python "$py" beauty.py third
python3 -B words.py third sample
```

The anonymous sheets use nine development files per family. Record each
choice and reason before opening the new key. The trial guard checks the
local score file. Reusing the published manifests gives a replay.

## Replay the 150 public fixtures offline

The shared cache is `~/.t3/projects/simple-md-blood/oracle/mermaid/`.
It contains the extracted public diagrams and `version.txt` with the
revision and SHA-256 digests of both manifests. The [results](RESULT.md)
give the revision and the hash of the original set. To restore the cache,
extract only the `.mmd` files as in the third trial, replacing `.run/pub`
with the shared folder.

Run the following in the Mac queue from this directory. The probe uses
the app's 16-point text size with fixed character widths. Use only the
open part during development. Run the closed part after freezing the
renderer. A repeat is a replay.

```sh
set -e
mkdir -p .run
../../bloodw build probe.main --release -o .run/native
for part in open closed; do
    python3 -B replay.py "$part"
    .run/native .run/"$part"-*.mmd
    bun oracle.mjs .run/"$part"-*.mmd
done
uv run --offline --python "$HOME/.local/bin/python3.12" --with shapely --with svg.path --with pillow python -B replay.py score open closed
.run/native --damage .run/open-*.mmd .run/closed-*.mmd
```

## Fourth public comparison

I froze [the first sample](fourth/first.tsv), [development cases](fourth/develop.tsv)
and [the final sample](fourth/last.tsv) at `1051c7a1`. Each row gives the split,
family, project, repository license, pinned URL, zero-based block number and
SHA-256 of the source bytes. For a standalone Mermaid file the block number is
zero. The 450 hashes are distinct. Each sample has 150 cases across Pele's
33 families. I reserved one place per family and allocated the other 117 in
proportion to the mix in 437 distinct Markdown diagrams from public projects.
The mix favors infrastructure and developer tools. The rarer families include
examples from Mermaid's own test suites.

| Sample | Blood drawn | Blood clean | Pele drawn | Pele clean | Blood word flags |
| --- | ---: | ---: | ---: | ---: | ---: |
| First, before changes | 132 | 77 | 150 | 68 | 7 |
| First, after changes | 149 | 97 | 150 | 68 | 1 |
| Final, once | 137 | 92 | 150 | 79 | 13 |

The Linux probe at `9c666b98` drew 24 families in the final sample. Pele drew
all 33. The [geometry check](geometry.py) counts text below nine points when
fitted to a 720 by 480 panel. The [word check](words.py) counts occurrences
Pele showed that Blood missed in paired drawings. It can flag line breaks,
dates on different tick intervals and markup. Neither check establishes that
a picture conveys the whole source.

### Second round

The previous final sample became development material. At `e5417e77` I froze
[150 more examples](fourth/second4.tsv) in the same proportions and chose
[20 pairs](fourth/pairs.txt) by seed before any renderer changes. On Linux,
`70c959be` drew all 450 previous examples. In the new sample, run once,
Blood drew 144 across 28 families and Pele drew 150 across 33. I preferred
Pele in 14 of the 20 pairs after viewing both themes. Blood missed two
titles and cut off a quoted point label at its colon.

The original checker applies the nine-point fit rule only to Blood.
I kept those scores and counted both ways on the same output.

| New sample | Blood clean | Pele clean |
| --- | ---: | ---: |
| Original check | 109 | 72 |
| Geometry alone | 140 | 72 |
| Geometry and nine-point fit for both | 109 | 59 |

Pele's fit estimate uses its SVG viewBox and text sizes, with a 16-point
default. Both sides use the same 720 by 480 panel. The estimates do not
measure the native reader.

### Third round

I froze [the next 150](fourth/third4.tsv) and [the 30 review numbers](fourth/pairs3.txt)
at `5ccb83d9`. On the new sample, `0a3afac0` drew 139 and Pele drew 150.
I preferred Pele in 19 of 30 shuffled pairs. These are my own choices after
seeing both themes. I could recognize some rendering styles.

| New sample | Blood clean | Pele clean |
| --- | ---: | ---: |
| Original check | 91 | 92 |
| Geometry alone | 125 | 92 |
| Geometry and nine-point fit for both | 91 | 73 |

The [label check](fourth/labels.py) reads a folder of saved `sheet-*.mmd`
files with their adjacent probe JSON, Pele model and all three SVGs.
Run `python3 fourth/labels.py DIRECTORY ...` after generating the outputs.
The checker reports labels missing from the scene or either SVG theme.
It accepts a line error with no labels and two empty exports as a marked
fallback. Run `python3 fourth/label_tests.py` for the quoted-colon and
wrapping regressions.

This check caught the cut-off quadrant name and two missing titles in the
previous release probe. On all five samples it found no missing normalized
labels in the new drawings. It checks distinct alphanumeric content, ignores
punctuation and cannot prove correct placement, repetition or completeness
when both parsers miss a declaration. Keep the occurrence and geometry
checks as separate evidence.
