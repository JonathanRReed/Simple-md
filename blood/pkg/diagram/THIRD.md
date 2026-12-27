# Third diagram trial

## What changed

[All 50 earlier losses](losses.txt) have one primary cause each. The
categories reflect the original notes and the published side key. I did
not have all 90 original sheets to inspect again.

| Cause | Pairs | Change |
| --- | ---: | --- |
| Space and legibility | 18 | Smaller gaps, balanced two-line captions, wrapped signatures, room for sequence numbers and loop text |
| Routes | 7 | Count return slots in rank cost, reduce crossings after ordering, align forward chains, try clear chords and use the upper group corridor |
| Mind map topics | 7 | Place tall subtrees first, shorten branches, thin strokes with depth and tint leaves |
| Requirement cards | 6 | Retain aligned columns, size the card for both insets and measure fallback glyphs in Core Text |
| Icons and contrast | 5 | Draw both lips of a cylinder and use the page text color for symbols |
| Git history | 4 | Retain the prior pick and merge marks, parse legacy headers, master and numeric layout options |
| Missing text or markup | 3 | Keep underscores inside identifiers and count every pie slice even if two labels look alike |

The renderer keeps the reader's font sizes. It uses 700 points to decide
whether to try a different direction on flexible graphs. It can exceed
that width. It keeps explicit directions. The new C4 parser accepts a
relation before either endpoint, separate frame and service namespaces,
and unnamed boundaries. The directional suffixes preserve the endpoints.
The layout still chooses their positions. Git spacing options remain
metadata. The old public Git file at round index 53 asks for a checkout
of a branch it never declares. Both readers refuse it.

Class diagrams take styles and class definitions. Flowchart link styles
accept a default, line width, dashes and hex colors. The graph adapter
underlines nodes with quoted link targets. Callbacks stay inert. This
does not create an interactive link. Frontmatter handling covers selected
settings. Markdown labels have limited emphasis support. The package
returns accessibility titles and descriptions. The page still passes the
full source as alt text. Wiring VoiceOver needs the page adapter, outside
the files assigned here. The native chart painter has 113 lines. Its
fallback measurement check used a Latin letter, a Greek letter, two
identical CJK characters and an emoji.

## What the numbers mean

I froze the [150 new examples](third.tsv) and [179 additional public
examples](sample.tsv) at `6ad2efb`. Each comes from Mermaid's public
fixtures at the [pinned revision](sources.py). This split tests syntax
and layout variety. It does not estimate usage. The 23 additional
families were development inputs. Only the first ten families were held
out. The [README](README.md) gives the commands.

Drawn means the renderer returned a drawing. Clean means the geometry
checker flagged no fault. Covered means every occurrence of a source word
that Pele displayed also appeared in Blood. This requires both drawings.
The last column counts all unmatched word occurrences over all source words
in files Blood drew. That count includes aliases, repeated references,
headers, configuration and fixture descriptions. The word comparison
ignores punctuation and placement. Shared omissions pass. It cannot
establish full semantic coverage.

## Held-out results

Blood returned 103 drawings. One C4 diagram had a shared path. Pele
returned 149 drawings with 114 clean. Its architecture score is unreliable
because the SVG checker expects labels inside the tiles. Blood rejected
all 15 requirements at the configuration or link check. It rejected seven
architecture inputs at the port check, six at the configuration or link
check and one at the declaration check. C4Deployment and C4Dynamic remain
unsupported. Two C4 drawings and one Git drawing missed five occurrences
shown by Pele. No drawing reproduced the entire raw source word multiset.

The choices column counts a separate nine development pairs per family.

Family | Cases | Drawn | Covered | Clean | Pele drawn | Pele clean | Blood choices | Absent source words
---|---:|---:|---:|---:|---:|---:|---:|---:
architecture | 15 | 1 | 1 | 1 | 15 | 0 | 2 | 57/60
c4 | 15 | 5 | 3 | 4 | 15 | 10 | 2 | 238/444
class | 15 | 15 | 15 | 15 | 15 | 14 | 5 | 655/858
er | 15 | 14 | 14 | 14 | 15 | 15 | 7 | 480/743
flowchart | 15 | 13 | 13 | 13 | 15 | 12 | 5 | 583/749
git | 15 | 13 | 12 | 13 | 15 | 11 | 3 | 746/904
mindmap | 15 | 14 | 14 | 14 | 15 | 15 | 3 | 302/517
requirement | 15 | 0 | 0 | 0 | 15 | 15 | 7 | -
sequence | 15 | 14 | 14 | 14 | 15 | 8 | 5 | 772/1118
state | 15 | 14 | 14 | 14 | 14 | 14 | 0 | 718/860
Total | 150 | 103 | 100 | 102 | 149 | 114 | 39 | 4551/6253

## Other public examples

The three quadrant fixtures came from the conformance suite. The other
families use the upstream end-to-end suites. A dash marks no comparison.

Family | Cases | Drawn | Covered | Clean | Pele drawn | Pele clean | Blood choices | Absent source words
---|---:|---:|---:|---:|---:|---:|---:|---:
agentflow | 8 | 0 | 0 | 0 | 8 | 8 | - | -
block | 8 | 0 | 0 | 0 | 8 | 8 | - | -
cynefin | 8 | 2 | 2 | 2 | 8 | 3 | - | 80/102
eventmodeling | 8 | 1 | 1 | 1 | 8 | 6 | - | 8/29
gantt | 8 | 7 | 6 | 7 | 8 | 8 | - | 371/464
info | 8 | 7 | 7 | 7 | 8 | 8 | - | 169/169
ishikawa | 8 | 4 | 4 | 4 | 8 | 8 | - | 95/185
journey | 8 | 6 | 6 | 6 | 8 | 8 | - | 275/474
kanban | 8 | 0 | 0 | 0 | 8 | 8 | - | -
packet | 8 | 6 | 6 | 6 | 8 | 8 | - | 215/412
pie | 8 | 8 | 8 | 8 | 8 | 8 | - | 286/436
quadrant | 3 | 3 | 3 | 3 | 3 | 3 | - | 52/65
radar | 8 | 2 | 2 | 2 | 8 | 6 | - | 81/151
railroad | 8 | 0 | 0 | 0 | 8 | 8 | - | -
sankey | 8 | 5 | 5 | 5 | 8 | 8 | - | 237/320
swimlanes | 8 | 0 | 0 | 0 | 8 | 5 | - | -
timeline | 8 | 8 | 8 | 8 | 8 | 8 | - | 215/508
tree-view | 8 | 4 | 4 | 4 | 8 | 4 | - | 48/73
treemap | 8 | 2 | 2 | 2 | 8 | 0 | - | 66/98
usecase | 8 | 0 | 0 | 0 | 8 | 6 | - | -
venn | 8 | 1 | 1 | 1 | 8 | 8 | - | 55/66
wardley | 8 | 0 | 0 | 0 | 8 | 0 | - | -
xychart | 8 | 8 | 6 | 8 | 8 | 8 | - | 410/502
Total | 179 | 74 | 71 | 74 | 179 | 145 | - | 2663/4054

## Anonymous comparison

I chose Blood in 39 pairs and Pele in 51. The target was 60 Blood choices
and at least five in each family. I committed [my choices](third.txt)
at `a3d03f8` before reading [the key](third.key). The sheet builder
excluded the earlier 90 paths, sampled nine sizes per family, randomized
the sides and alternated light and dark. I saw 15 sheets of six pairs at
864 by 1116 pixels. Each drawing fit its own half. I knew the styles and
some source examples. These are one agent's preferences. The old app's
installed packages contained Pele and no standalone Mermaid renderer, so
I skipped the conditional second comparison.

I preferred Pele in all nine state pairs. Its nested frames showed more
depth and its wide forks left room for labels. Its architecture icons,
C4 groups, Git commits and long mind map branches were often clearer.
Blood's ER rows, requirement values and flowchart links were easier to
follow. Several CJK examples in the headless sheets had missing glyphs
or text wider than the outlines. These sheets use fixed metrics and an
SVG renderer. They cannot qualify native page rendering.

The six smaller sheets show Blood on the left in both themes at a common
scale. The [retry path](pictures/third-retry.png) still turns at Idle,
but the approach has more room. Loading now sits below Idle. The
[command path](pictures/third-command.png) passes above Window.
Compare [decision exits](pictures/third-decision.png),
[C4 boundaries](pictures/third-boundaries.png),
[topic branches](pictures/third-topics.png) and
[requirement columns](pictures/third-columns.png).

## Geometry

The medians below list Blood first and Pele second. See the
[metric definitions](RESULT.md#measurements). Pairs require two drawings.
No held-out requirement pair qualified.

Type | Pairs | Bends | Degrees | Stretch | Straight | Crossings | Area kpt² | W/H | Empty | Gap | Offset
---|---|---|---|---|---|---|---|---|---|---|---
architecture | 1 | 0.00/0.00 | 0.00/0.00 | 1.00/1.00 | 1.00/1.00 | 0.00/0.00 | 31.01/22.08 | 2.39/2.61 | 0.66/0.66 | - | -
c4 | 5 | 1.12/0.12 | 67.53/22.46 | 1.78/1.01 | 0.75/0.88 | 1.50/1.00 | 108.08/123.15 | 0.79/2.12 | 0.58/0.55 | 7.80/1.29 | -
class | 15 | 1.88/0.88 | 105.75/63.91 | 1.09/1.03 | 0.67/0.62 | 0.00/0.00 | 99.00/52.63 | 1.51/1.26 | 0.56/0.34 | 6.80/0.00 | 0.00/0.00
er | 14 | 1.33/1.33 | 73.89/113.14 | 1.09/1.21 | 0.33/0.33 | 0.00/0.00 | 159.35/111.45 | 1.27/1.35 | 0.69/0.65 | 9.75/0.00 | -
flowchart | 13 | 0.00/0.00 | 0.00/0.00 | 1.00/1.00 | 1.00/1.00 | 0.00/0.00 | 61.95/48.00 | 1.38/1.74 | 0.72/0.77 | 6.34/0.00 | 0.00/0.00
git | 13 | 0.57/0.57 | 69.11/40.76 | 1.01/1.03 | 0.71/0.71 | 0.00/0.00 | 235.32/74.53 | 1.30/0.98 | 0.97/0.94 | - | 79.80/48.19
mindmap | 14 | 1.00/1.00 | 55.58/56.26 | 1.02/1.03 | 0.50/0.50 | 0.00/0.00 | 104.10/125.50 | 4.64/4.45 | 0.69/0.73 | - | -
sequence | 14 | 0.00/0.00 | 0.00/0.00 | 1.02/1.00 | 1.00/1.00 | 0.00/0.00 | 280.69/149.40 | 0.99/1.04 | 0.88/0.83 | 8.80/7.50 | -
state | 14 | 0.87/0.58 | 47.00/35.36 | 1.03/1.03 | 0.65/0.75 | 0.00/0.00 | 171.38/137.27 | 0.48/0.52 | 0.88/0.87 | 6.80/0.00 | 0.00/0.01

### Retired second trial

On the old 150, Blood drew 149 with 146 clean. Three flowcharts had six
shared paths. The earlier candidate drew 135 with 129 clean. The paired
C4 sample grew from ten to fifteen, so its change in straight lines from
17% to 50% reflects both drawing changes and different membership.
The older first trial had 149 drawn and 140 clean, with 24 shared paths,
two small bends and one line through text.

Type | Pairs | Bends | Degrees | Stretch | Straight | Crossings | Area kpt² | W/H | Empty | Gap | Offset
---|---|---|---|---|---|---|---|---|---|---|---
architecture | 15 | 0.00/0.00 | 0.00/0.00 | 1.00/1.00 | 1.00/1.00 | 0.00/0.00 | 143.87/64.42 | 1.51/1.27 | 0.79/0.82 | - | -
c4 | 15 | 1.25/0.25 | 78.16/44.83 | 1.15/1.02 | 0.50/0.75 | 0.00/0.00 | 751.93/598.50 | 0.75/2.28 | 0.74/0.74 | 14.00/3.86 | -
class | 15 | 1.44/1.74 | 99.99/110.92 | 1.12/1.09 | 0.33/0.16 | 0.00/0.00 | 941.30/772.41 | 0.75/1.11 | 0.64/0.61 | 6.80/0.00 | 0.00/94.44
er | 15 | 1.33/2.19 | 75.79/172.10 | 1.08/1.22 | 0.43/0.12 | 0.50/0.00 | 752.01/688.46 | 1.03/1.02 | 0.63/0.66 | 6.96/0.00 | -
flowchart | 14 | 0.97/1.14 | 59.26/86.39 | 1.06/1.06 | 0.58/0.45 | 0.00/0.00 | 548.45/524.30 | 1.19/1.29 | 0.83/0.81 | 6.80/0.00 | -
git | 11 | 0.71/0.71 | 55.07/51.36 | 1.08/1.03 | 0.65/0.65 | 0.00/0.00 | 271.81/150.02 | 5.05/2.00 | 0.94/0.93 | - | -
mindmap | 14 | 1.79/1.78 | 98.53/94.98 | 1.03/1.04 | 0.11/0.11 | 0.00/0.00 | 401.16/325.32 | 2.06/2.75 | 0.73/0.82 | - | 0.00/0.00
requirement | 11 | 0.00/0.00 | 0.00/0.00 | 1.00/1.00 | 1.00/1.00 | 0.00/0.00 | 108.01/87.67 | 0.96/0.83 | 0.37/0.35 | 20.09/0.00 | -
sequence | 15 | 0.00/0.00 | 0.00/0.00 | 1.00/1.00 | 1.00/1.00 | 0.00/0.00 | 692.07/345.98 | 1.44/1.56 | 0.89/0.85 | 8.80/7.50 | -
state | 14 | 1.59/1.50 | 99.07/120.65 | 1.20/1.15 | 0.28/0.33 | 0.00/0.00 | 287.21/305.00 | 0.70/1.02 | 0.88/0.87 | 11.03/0.00 | 89.40/31.82

## Verification

I ran the release probe at `f08cd3d` on an Apple M4 Pro in mac-slot with
4 GB and a 300 second limit. The first test run exposed a low-contrast
link on black and a shortcut that removed one decision curve. I lightened
the link and kept both decision curves. The final run started at load
8.22, 10.56, 13.44. Each check ran once on that revision.

* `../../bloodw check` and `../../bloodw lint` passed.
  `../../bloodw test -k 'diagram.'` passed all 84 tests.
* `judge.py work real trial round sample` found zero geometry faults in
  715 of 720 work files and 59 of 60 repository files that drew. Six fell
  back. The separate word check flagged six drawn files in those two
  sets, including ticks and formatting marks.
* At load 9.57, 10.61, 13.34 the probe measured 31 warm runs per input
  in [cases.py](cases.py) and [stress.py](stress.py). Median times were
  0.058708 ms for 50 nodes, 0.623792 ms for 500 and 0.949500 ms for a
  500-node cycle. The 5,000-node chain reached the statement limit on
  line 4097 in 0.202333 ms.
* `python3 -B edits.py .run/native` widened one label in 200 trees.
  The median of the other nodes' median movements was 5.04 points.
  The 90th percentile was 28.8 and the largest was 48.
  After editing, 168 of 200 trees fit within 700 points.
* `.run/native --fuzz` with work files, trial indices 0 through 44 and
  sample indices 88 and 136 handled 300,000 mutations with seed 2519
  without a crash. It accepted 88,595. The longest took 1.558 ms.
* `bash trial.sh .run/native third` ran once at load 12.01, 11.10, 13.50.
  The word and geometry summaries used the saved output. I used Python
  3.12 for the final table because the system Python lacks strict zip.
* At load 13.08, 11.39, 13.56, after the release build with
  `app/alone build app.main --release`, all four
  `tools/proofs APP window viewer output run` checks passed.
