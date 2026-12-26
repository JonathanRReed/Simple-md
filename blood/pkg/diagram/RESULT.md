# Diagram comparison

Candidate `d8fd0331bb03bfd4f9477e68ceca7e0d52af9fee` matched 48 of 102
held-out diagrams and 279 of 470 working diagrams in the twelve requested
types. It is too early to replace Pele. The acceptance decision alone matched
97 of 102 held-out cases. The first difference was text in 34 cases, edges in
eight and values in two. Five more could not be verified and counted as misses.

| Type | Held out | Work | Blood ms | Pele ms |
| --- | ---: | ---: | ---: | ---: |
| Flowchart | 12/14 | 108/147 | 0.0573 | 0.3086 |
| Sequence | 1/6 | 15/50 | 0.0078 | 0.0666 |
| Class | 4/6 | 20/49 | 0.0184 | 0.1541 |
| State | 1/6 | 16/33 | 0.0127 | 0.0764 |
| ER | 4/28 | 5/13 | 0.0194 | 0.1147 |
| Gantt | 1/6 | 6/25 | 0.0078 | 0.0719 |
| Pie | 4/6 | 11/15 | 0.0104 | 0.0415 |
| Git | 6/6 | 36/49 | 0.0202 | 0.0513 |
| Mind map | 6/6 | 20/27 | 0.0140 | 0.0472 |
| Timeline | 4/6 | 18/26 | 0.0085 | 0.0402 |
| Quadrant | 4/6 | 10/15 | 0.0084 | 0.0359 |
| XY | 1/6 | 14/21 | 0.0034 | 0.0568 |

## What counted

[sources.txt](sources.txt) lists 216 Mermaid files at revision
`ef22d26f0e006097633e95145c004f625708b6da`. Each type has a syntax document,
an examples file and 16 Mermaid end-to-end diagram fixtures. The split uses
a hash of each path before reading it. Each type has 12 working files and six
held out. Several files contain multiple diagrams. The local split uses
the same ordering over tracked Markdown, docs and app test files. Extraction
finds fences and literal diagram strings. It does not execute test code or
expand generated cases, so it cannot certify complete local coverage.
The 36 extracted local examples include four working cases outside the
twelve types. See [work](work.tsv) and [held](held.tsv) for source path,
zero-based example number, type and first difference.

Both renderers must reject or both must accept. On acceptance the judge checks
directed endpoint and label triples, chart data and the visible text set.
It compares the native scene to Pele's parsed model and SVG. Line wrapping,
automatic labels, generated IDs and cell splitting can cause misses.
Text set equality alone cannot detect a label attached to the wrong node.
Gantt comparisons derive dates from Pele's raw tasks and exclude unsupported
calendars from successes. No pixel similarity or visual preference is implied.

## Geometry and pictures

Across 445 working and 97 held-out nonempty scenes the checks found two
working endpoints off the border by more than half a point out of 2402 checked
and two overlapping held-out label pairs. There were no detected node overlaps,
labels on unrelated nodes, text boxes outside their node boxes or bounds
violations. Tests use rectangular text boxes and graph nodes. They do not
test glyph outlines, rotated text, subgraph endpoints, stroke thickness or
every sequence and chart shape. Pele had zero overlaps and zero out-of-bounds
rectangles among 865 translated node rectangles in 272 SVGs. The other
Pele checks lack equivalent geometry. The [sheets](pictures) use fixed samples,
one per type, with Blood on the left and Pele on the right. The headless
renderer resolves Pele's CSS variables for light and dark backgrounds.

## Timing and robustness

The Mac queue ran [qualify.sh](qualify.sh) on an Apple M4 Pro. Load averages
were 7.89, 8.94 and 10.00 at entry. The table gives medians of 31 warm runs
per input in [cases.py](cases.py). Flowchart uses 50 nodes. Other samples
use 12 entries, with two series of 12 for XY. Blood measures parsing and
layout with fixed text metrics. Pele's public render call also serializes
SVG. Different output costs and incomplete features limit speed comparisons.

| Chain | Blood ms | Pele ms | Target ms |
| --- | ---: | ---: | ---: |
| 10 | 0.0102 | 0.1130 | 0.2 |
| 50 | 0.0573 | 0.3086 | 1 |
| 500 | 0.5022 | 1.9891 | 10 |

The first fuzz run trapped on a missing relationship target. A regression
test covers the bounds check. The final release probe ran 100000 random
and 200000 mutated inputs with seed 2519. It accepted 67863. No crash or
run over 50 ms occurred. The maximum was 0.1065 ms. Inputs use the twelve
small sheet samples and random bytes. This does not prove a worst-case bound.
See [queue receipts](receipts.txt) for the test, timing and comparison runs.

The remaining 21 types need grammar-specific parsers, semantic fixtures and
layout rules for their geometry. They can reuse the scene, palette, measures,
scales and comparison scripts. The next priority is to retain token spans and
close the existing label, calendar and connection gaps before extending coverage.
