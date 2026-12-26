# Native diagrams

Use Blood's MIT mermaid package for parsing flowcharts, sequences, states and pies,
and for graph layout, routing, text measurement and drawing. It already handles
grouping, cycle breaking and label clearance. Keep those paths until a replacement
beats them on the same inputs without a regression. Extend the scene with source
locations, accessibility data and the other diagram types here.

## Calling the package

Call `diagram.draw(bytes, style)` for UTF-8 with a fixed text measure.
Call `diagram.render(source, style, measure)` with a `mermaid.TextMeasure` for
host fonts. Supply a `mermaid.Style.light()` or `mermaid.Style.dark()` palette
and adjust its fields before rendering. Coordinates and font sizes use points.

Use `Drawing.kind` for dispatch. The shared `scene` stores flat fills, triangles,
strokes and text runs. Its own kind field has only the four Blood variants.
Use the drawing's kind for the other eight. The page spike shows the paint order.
No code here imports UI or macOS libraries. The old app runs only in the judge.

`items` holds node names, edge endpoints, chart values and inert link and config
statements. `labels[i]` gives the source range for `scene.labels[i].text`.
Ranges cover a source line, with zero-based byte offsets and an exclusive end.
Line numbers start at one. The four built-in parsers discard spans. The package
reconstructs these by word and edge order. Repeated words, chains, generated
labels and multiline declarations can point to the wrong line or the header.
`title` and `description` carry accessibility metadata. On error, inspect
`line` and `error`. A syntax error can leave a prefix drawing. Keep the last
good scene in the caller if an edit leaves no usable prefix.

The input cap is 262144 bytes, 8192 lines, 16384 bytes per line and 4096
nonempty statement rows. Graphs allow 600 nodes and 1500 edges. Blood also
bounds nested graphs, label sizes and dummy nodes. XY allows 1500 values.
Quadrant charts allow 600 points and Gantt allows 600 rows. The quadrant
placement search is quadratic within its cap. The timing tests cover chains,
which do not establish complexity for dense or adversarial graphs.

## Coverage

This is a first implementation. It does not pass the no-regression rule.
Classic flowchart shapes use Blood. Extended shapes map to classic outlines,
with a rectangle fallback. The shared tokenizer tracks source rows, metadata
and links. Blood still tokenizes the four built-in grammars internally.
Config applies selected spacing and font settings and XY data labels.
Link styling covers indexed hex stroke colors. Emphasis applies to whole
runs. Complex Markdown, additional shape properties, nested class namespaces,
crowded charts, ER attribute columns and some sequence syntax need work.
Gantt supports ISO dates, durations and earlier dependencies. It still lacks
exclusions and other calendars. Git and mind map use layered graphs.
The app adapter, UI accessibility tree and editor integration remain separate.

## Reproducing the checks

Run in this directory with Blood 0.0.23 and the shared old app installed.
The two sources.py commands download the frozen upstream split from
raw.githubusercontent.com. Run the held command only for final scoring.
The downloaded sources, executables and temporary outputs stay in `.run`.

```sh
python3 sources.py work
python3 cases.py work
../../bloodw check
../../bloodw lint
../../bloodw test -k 'diagram.'
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 210 -- bash qualify.sh
python3 sources.py held
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 150 -- bash compare.sh
```

The comparison uses Bun only to call installed Pele 1.8.0. The headless sheet
builder uses resvg-py and Pillow through uv. See [results](RESULT.md).
