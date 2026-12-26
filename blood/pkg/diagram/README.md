# Native diagrams

This package parses and lays out subsets of 33 Mermaid families in Blood 0.0.23.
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
direction and keep the alternate if it fits within 700 points. It also
packs loose boxes into rows.

[The route solver](solver.blood) indexes the occupied rectangles and strokes
in strips 96 points wide. It tests both halves of a proposed bend before
accepting it. When a box blocks the path, it tries straight runs with two
turns on either axis. A failed search returns a line number and an error.
The reader then shows the source. The search has a budget of 400,000 strip
entries and comparisons. The input and intermediate layout caps still apply.
These bounds do not constitute a wall clock deadline.

Git places commits in time order on branch rows. Mind maps assign the tallest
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
`line` and `error`. A syntax error can leave a prefix drawing. Show the source and error
instead of rendering that prefix.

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
routing across container boundaries, some arrow variants, nested namespaces
and calendar conventions. Gantt handles ISO dates, years, clock times,
durations, exclusions, inclusions, dependency dates, milestones and vertical
markers. Its calendar
loop has a 50000-day work budget. Some point and relation label searches scan
earlier labels and have quadratic worst cases within the caps.

Journey accepts plain steps, optional people, section headings and integer
scores from 1 to 5. Block requires an explicit column count and one square
block per statement. A stack can contain a single column of square blocks.
C4 accepts context, container and component headers, named boundaries,
Node, dotted aliases, forward references, Rel, Rel_Back, BiRel and
the short directional Rel suffixes. These suffixes preserve the relationship
direction. They do not force a specific side of a box. It records recognized
style and layout hints as metadata. The reader controls color and spacing.
Architecture supports junctions, mixed axes and local symbols. An external
icon name appears as text. The renderer never loads an icon pack.
Requirements support forward references, directions, class styles and
properties. Radar accepts three to eight axes, up to four curves in axis
order and a positive maximum. Treemap accepts quoted positive leaves
with at most one level of named groups.

### Additional syntax

The [tests](outline_tests.blood) give small inputs and check labels and
refusals. These are narrow subsets. Unsupported statements should show
the source. A family count alone says little about document coverage.

| Header | Accepted input |
| --- | --- |
| treeView-beta | Indented file and directory names with an optional title |
| ishikawa, ishikawa-beta | An effect, causes and one level of details |
| info | The header alone identifies the local renderer |
| usecase-beta | Actors, named use cases and plain associations |
| agentflow-beta | Simple named steps with square labels and directed links |
| swimlane-beta | Named subgraphs and plain steps with directed links |
| eventmodeling | Numbered tf frames with a kind and an entity |
| venn-beta | Two equal sets with quoted text and an optional intersection |
| cynefin-beta | Named domains and quoted items |
| wardley-beta | Anchors, components with coordinates and dependencies |
| railroad-ebnf-beta | Named sequences of literals and references |

The page adapter and accessibility tree are outside this package.

## Reproducing the checks

Run in this directory with Blood 0.0.23 and the shared old app installed.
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
