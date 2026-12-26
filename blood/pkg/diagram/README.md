# Native diagrams

Follow the Mermaid grammar and drawing conventions used by Pele 1.8.0.
See [NOTICES](NOTICES) for its MIT license. Use Blood 0.0.23 for the
drawing commands, text measurement interface and the existing layered graph
engine. Flowchart and sequence parsing, adjacent flowchart routes, sequence
layout and the seven chart and tree layouts live here. The state parser and
graph placement still depend on Blood. The port remains incomplete.

## Calling the package

Call `diagram.draw(bytes, style)` for UTF-8 with a fixed text measure.
Call `diagram.render(source, style, measure)` with a `mermaid.TextMeasure` for
host fonts. Supply a `mermaid.Style.light()` or `mermaid.Style.dark()` palette
and adjust its fields before rendering. Coordinates and font sizes use points.

Use `Drawing.kind` for dispatch. The shared `scene` stores flat fills, triangles,
strokes and text runs. Its own kind field has only the four Blood variants.
Use the drawing's kind for the other eight. The page spike shows the paint order.
For a vertical XY title, rotate the run at `Drawing.vertical_label` by minus
90 degrees around the center of its box. The probe does this when exporting
SVG. The existing page spike does not handle rotation. The scene has no page
frame. No code in the library imports UI or macOS libraries. The judge calls
the installed copy of Pele in a separate process.

`items` holds node names, edge endpoints, chart values and inert link and config
statements. `labels[i]` gives the source range for `scene.labels[i].text`.
Offsets count UTF-8 bytes and exclude the end. Lines start at one. Flowchart
tokens retain source offsets, including those for chained arrows and their
labels. Sequences and charts keep statement ranges. Class, ER and state still
rely in part on a word index and edge order. Those ranges can be wrong for
repeated identifiers, groups, wrapped text and implicit or generated labels.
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

The tests cover the twelve diagram families in [RESULT.md](RESULT.md).
The package does not meet the replacement criteria. Remaining work includes
the full set of extended shape outlines, compound styles, inline font changes,
group and cycle routing, actor glyphs and arrow variants, nested namespaces,
class notes and calendars beyond ISO dates. Gantt supports durations, exclusions,
inclusions, dependency dates, milestones and day or week ticks. Its calendar
loop has a 50000-day work budget. Some point and relation label searches scan
earlier labels and have quadratic worst cases within the caps. The page adapter
and accessibility tree are outside this package.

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
