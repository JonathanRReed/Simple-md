# Native diagram results

## Source fidelity, round nine

**Changed after this round.** Settings that only change looks no longer
replace a drawing by an error: `fontFamily`, `themeCSS`, `htmlLabels`,
`rotateCommitLabel`, `randomize`, unknown `layout` names, unknown icons,
sprites and classes, and an unclosed directive are ignored. All 150 draw
again and 149 are clean. `open-state-07` has type below 9 points. The 23
sources below that returned errors earn no credit, so 75 stays 75.

The renderer at `728d63f5` earned **75 of 150** in my manual review.
I carried forward the 40 original credits and the 15 additions below.
The [review of all 95 misses](fidelity-9.tsv) groups each source by its
first problem. Twenty now pass. A source stays excluded if any other
problem remains. For example, the new shape outlines still use approximate
Redux colors. The original review and fixture manifests are unchanged.

The baseline drew 150. This version drew 127. All 127 passed geometry
and panel fit. Of these, Pele drew 126 and the word check flagged none.
The other 23 sources now return line errors for nine font requests,
eight HTML label requests, two TALA layouts, random placement, label
rotation, an undefined class and an incomplete directive. The existing
page adapter shows source on error. This was a headless test.

The deployment example applies all five caption offsets, including the
three previously blocked. The component example limits five of eight
moves to avoid collisions. The renderer moves the gap in the line with
the caption and records partial moves as unapplied. Direction suffixes
still do not pick C4 ports.

The sequence geometry check previously rejected a tip eight points
from a lifeline even when a four-point-radius circle joined them. The
[new probe](geometry_tests.py) requires the same shaft to touch the
circle and checks the other side. Moving the tip or the lifeline by
one point or changing the shaft group still fails.

I froze [40 more sources](unseen.mmd.txt) in `f44715c1`. Split them
at lines containing only `%% next`. I ran them once after freezing the
renderer. I checked the saved labels and connections. All 39 drawings
passed geometry, fit and word comparison. Number 36 failed at line 3
on a block row with a space. Pele drew all 40. I made no repairs after
this run.

| Offline set | Available | Drawn | Clean with fit | Compared words | Flagged |
| --- | ---: | ---: | ---: | ---: | ---: |
| Work | 372/720 | 327 | 297 | 325 | 3 |
| Held | 140/144 | 121 | 110 | 121 | 1 |
| Sample | 179/179 | 74 | 65 | 74 | 3 |

Small fitted text accounted for 30 work, ten held and nine sample
flags. Held also had four kinks and a detached head. The baseline had
the same kink and head counts. The offline cache lacked the external
repository sets and the other work and held sources.

Blood check and lint passed. The test command reported 132 passes,
including two cached results. Both mutation runs finished 300,000
inputs without a crash. I alternated the order of the
two release probes across 24 pairs, taking the median of 31 warm
layouts per chain and then the median across pairs. Fifty nodes took
61.33 and 60.56 microseconds before and after. Five hundred took
651.73 and 626.29. Median movement stayed at 5.04 points for 200
renames and 10.14 for 200 insertions. The 90th percentiles stayed at
28.80 and 57.60 points respectively.

## Themes, fit and reader exports, December 27

I replayed [the same 150 sources](third.tsv) against fc96ddd4 and the
new renderer. All 150 drew in both builds. The independent geometry
and 720 by 480 point fit check passed 147 before and 150 after.
The three fixes cover closed-c4-10, closed-sequence-09 and closed-sequence-10.
C4 still rejects three requested label offsets that would overlap other ink.

I kept the [previous review](fidelity.tsv) and credited 15 more sources,
for 55 of 150. This is a manual source review, separate from geometry.
I compared the 83 changed drawings at equal scale. I also reviewed the
40 existing reference pairs, which have different source hashes.
The 150-source cache had no matching reference pictures. After normalizing
line wrapping, both probes reported identical ordered non-configuration
items and identical visible word counts per source. This checks for
regressions but cannot detect a mistake shared by both builds.

| Additional source | Reason |
| --- | --- |
| open-architecture-01 | separate return lanes |
| open-er-05 | hand-drawn outlines |
| closed-er-10 | hand-drawn outlines |
| closed-er-11 | base palette and primary fill |
| closed-er-13 | hand-drawn outlines |
| open-flowchart-03 | dark palette |
| open-flowchart-05 | divided rectangle |
| closed-flowchart-07 | forest palette |
| open-git-06 | neutral branch colors |
| open-mindmap-03 | classic dark palette |
| open-mindmap-04 | classic palette and hand-drawn bang outlines |
| closed-mindmap-08 | dark palette |
| closed-mindmap-11 | classic palette and hand-drawn square outlines |
| open-requirement-04 | hand-drawn outlines and class precedence |
| closed-requirement-10 | hand-drawn outlines and direct styles |

I left approximate Neo and Redux palettes, uncertain styles and
unsupported layout settings out of the count. The hand-drawn style
uses native contours and preserves the original connector paths.
The catalog repeats actor headings at the top of the second column.

### Timing and limits

I ran both release probes in mac-slot on the M4 Pro. I used the same
150 files with names starting with `bench-` and no sheet output.
The probe times 31 warm calls to `diagram.render` per file with fixed
text widths. I summed the 150 medians per run and took the median of
ten runs per build, alternating the order. Load went from 3.27, 5.69,
6.31 to 4.22, 5.70, 6.29. The totals were 2.255 ms before and
2.212 ms after. This measures layout only. An earlier five-run pass
with extra SVG exports between files varied widely and gave medians
of 2.793 and 3.030 ms.

I ran `probe.main --fuzz` and `probe.main --damage` once each on the
150 files with seed 2519. Load ended at 4.18, 5.64, 6.26. Each ran
300000 cases. The slowest calls took 0.207 and 0.143 ms rounded up.
`/usr/bin/time -l` reported peak footprints of 2359584 and 2130208
bytes. The six `stress.py` cases ran 31 times each. The 500-node cycle
drew and the five oversized inputs returned line errors.

The reader checks use [a headless drive](../../app/proof/chart) and
[a separate private pasteboard test](../../app/proof/chart_board.m).
I checked the viewer and failure images and extracted text from both
PDFs to confirm the controls were absent. The viewer magnifies a cached
bitmap. These checks do not cover a live window or a physical display.

## Source fidelity and full-panel fit, December 26

The release probe returned 150 drawings. **40 of 150 earned full source
credit** in the [fixture review](fidelity.tsv). These are different
counts. Pele returned 149 drawings. I did not score Pele for fidelity.

I compared the source, the supported settings in the [style inventory](README.md#author-styling-and-layout)
and the probe output. I screened visible words against the source words
also displayed by Pele, allowing the generated database type to spell
out a DB suffix. I excluded unsupported themes, looks, fonts, layout
engines, external assets and uncertain styling, even if the drawing
looked reasonable. A setting kept only as metadata did not get credit.
I checked the folded state example against its source because Pele
rejected it. This is a conservative review of these inputs. The word
check cannot prove label ownership or equivalent meaning.

The two halves of the [public set](third.tsv) had already been scored.
I used the prior failures in this round. The split names in the review
identify inputs and do not represent a new blind trial.

| Kind | Prior drawings | Current drawings | Full source credit | Pass geometry and fit |
| --- | ---: | ---: | ---: | ---: |
| Architecture | 14 | 15 | 5 | 15 |
| C4 | 14 | 15 | 8 | 14 |
| Class | 15 | 15 | 4 | 15 |
| ER | 15 | 15 | 2 | 15 |
| Flowchart | 15 | 15 | 3 | 15 |
| Git | 15 | 15 | 8 | 15 |
| Mind map | 15 | 15 | 2 | 15 |
| Requirement | 14 | 15 | 0 | 15 |
| Sequence | 14 | 15 | 6 | 13 |
| State | 15 | 15 | 2 | 15 |
| Total | 146 | 150 | 40 | 147 |

Every requirement fixture requested a look or layout we do not reproduce.
The 40 comparison pairs are separate from these 150. I reused the 40
source hashes and appearances from sheet 6, then randomized the sides.
All 80 panels contained drawings. I inspected selected pairs including
the banking layout, nested services, junction, hub, bends and cherry picks.
Pele still makes the longer banking relationships easier to trace.

### What the fit check missed

[geometry.py](geometry.py) now uses the smaller of 1, 720 divided by
drawing width and 480 divided by drawing height. The 3:2 panel is a
comparison target. The [reader](../page/chart.blood) uses the column
width and allows scrolling. These fixed-metric results do not measure
native text on a display.

| Comparison pair | Old width-only pt | Old full-panel pt | New full-panel pt |
| --- | ---: | ---: | ---: |
| 17 | 11.01 | 4.05 | 9.02 |
| 23 | 9.53 | 5.31 | 9.44 |

The previous 146 drawings had no width-only failures. With the new
checks they had 15 fit failures and 13 slanted architecture segments.
The 150 new drawings had three fit failures, one C4 deployment and two
sequences. There were no other measured faults. The 40 comparison
drawings went from two fit failures and 21 slanted segments to zero.
The checker tests architecture paths against unrelated service boxes.
It allows short right-angle curves. It cannot detect every doubled-back
route, distinguish all crossings or assess legibility of fallback glyphs.

### Checks

I ran each probe once in the Mac queue on the M4 Pro. The earlier build
started at load 8.98, 8.38, 9.09 and the stricter baseline checks at
11.61, 9.28, 9.36. The final [qualification](qualify.sh) started at
7.75, 9.07, 9.22. The [50 and 500 node chains](cases.py) took 0.060125
and 0.635958 ms before, then 0.062917 and 0.692292 ms after. Each time
is the median of 31 warm calls. The [500 node cycle](stress.py) took
2.303 ms at the median and 80.472 ms at worst. Three further runs of 31
calls at load 10.32, 9.87, 9.53 had cycle medians of 0.929, 0.959 and
0.970 ms. Their maximum was 1.175 ms. I do not know the cause of the spike.

Check, lint, the Python geometry tests and the feature inventory passed.
Of 108 diagram tests, 106 ran and two came from cache. The release probe
ran 300,000 random and mutated inputs, then 300,000 cuts and swaps at
load 8.60, 9.21, 9.27 across the 150 fixtures, local inputs and both
comparison sets. No case crashed or took more than 50 ms. The slowest
cut or swap took 38.67 ms. For 200 edits of each kind, the median
movement was 5.04 points for renames and 10.14 for insertions.

## Public replay, December 26

Blood drew 146 of 150 public inputs. Pele drew 149. The table compares
the [published trial](THIRD.md) with the uncommitted renderer before and
after the second pass on `c881a4e`. Each row has 15 inputs. Drawing a
fixture does not establish that every label, style or relationship matches.

| Kind | Published | Before | After | Pele |
| --- | ---: | ---: | ---: | ---: |
| Architecture | 1 | 10 | 14 | 15 |
| C4 | 5 | 14 | 14 | 15 |
| Class | 15 | 15 | 15 | 15 |
| ER | 14 | 14 | 15 | 15 |
| Flowchart | 13 | 13 | 15 | 15 |
| Git | 13 | 15 | 15 | 15 |
| Mind map | 14 | 14 | 15 | 15 |
| Requirement | 0 | 14 | 14 | 15 |
| Sequence | 14 | 14 | 14 | 15 |
| State | 14 | 14 | 15 | 14 |
| Total | 103 | 137 | 146 | 149 |

I verified [the manifest](third.tsv) against Mermaid revision
`ef22d26f0e006097633e95145c004f625708b6da`.
The SHA-256 of the manifest, including paths and file hashes, is
`3ceda614179ab85c60db12378e4414abfe0d26b2ff4c4b1f8747c6d7fcc36664`.
The [replay](replay.py) sorts each family by content hash and alternates
seven and eight development files. The closed 75 stayed unrendered this
round until the renderer was frozen. These examples have a published score
and are not a new independent sample.

The final renderer drew all 75 development files and 71 closed files.
It fell back to source on a cross-group alignment, a C4 declaration,
a requirement relationship and a sequence routing failure. I made no
renderer changes after the closed run. Both versions used the updated
[checker](geometry.py). Before, it found one shared route, one line
along a C4 border and two examples with type smaller than 9 points at
720 points wide. After, it found no faults in the 146 drawings. The
fit check uses fixed metrics before the reader's scrolling safeguard.

I ran the release probes once each in the Mac queue on an M4 Pro at load
6.94, 8.20, 9.23. For 31 warm runs of the [flowchart chains](cases.py),
the 50 and 500 node medians were 0.058500 and 0.643333 ms before at load
7.53, 9.34, 10.00. [Qualification](qualify.sh) measured 0.060542 and
0.618000 ms after at load 7.03, 8.27, 9.27. All 100 diagram tests passed.
The final test invocation reused cached results. The preceding run
executed 98 and reused two. [Edit movement](edits.py) stayed at medians
of 5.04 points for 200 renames and 10.14 for 200 insertions.

The probe ran 300,000 random and mutated inputs during qualification.
At load 6.86, 8.14, 9.20 it ran another 300,000 cuts and swaps over all
150 public fixtures, the local sets and the gallery candidates. Neither
run crashed or exceeded 50 ms per case. The separate A/B sheet contains
ten other public examples per family, selected in path hash order from
distinct bodies that both renderers drew. Both sides use Helvetica and
a shared palette where the SVG permits. Authored styling can still differ.
I checked all 80 panels for content and sampled both appearances. The
sheet has no preference score. I did not test native app rendering.

## Offline regression check, December 26

I compared the release probe at `c881a4e` with the local edits in the
Mac queue on an M4 Pro. The [third trial](THIRD.md) remains the latest
public score. The downloaded Mermaid inputs and original state sheets
were absent. I used no network sources.

The development set contained 178 distinct strings from the package
examples, local app tests, diagram unit tests and six earlier picture
sources. I added twelve examples and repeated four earlier drawings for
visual review. Some test strings are malformed by design. This counts
inputs that produced drawings, including repeats. It does not measure
Mermaid coverage. The same version of [geometry.py](geometry.py) found
two kinks before and no faults after. Both kinks were in a horizontal
state fork. The replay ran once at load 9.02, 10.26, 10.35.

| Header | Inputs | Drawn before | Drawn after |
| --- | ---: | ---: | ---: |
| agentflow-beta | 2 | 1 | 1 |
| architecture-beta | 6 | 3 | 6 |
| block-beta | 2 | 1 | 1 |
| C4 | 6 | 4 | 6 |
| classDiagram | 10 | 9 | 9 |
| cynefin-beta | 2 | 1 | 1 |
| erDiagram | 3 | 3 | 3 |
| eventmodeling | 2 | 1 | 1 |
| flowchart | 44 | 42 | 42 |
| Fragments or unknown headers | 11 | 0 | 0 |
| gantt | 12 | 8 | 8 |
| gitGraph | 14 | 13 | 13 |
| info | 1 | 0 | 0 |
| ishikawa | 3 | 2 | 2 |
| journey | 6 | 2 | 2 |
| kanban | 2 | 2 | 2 |
| mindmap | 5 | 5 | 5 |
| packet | 2 | 1 | 1 |
| pie | 4 | 4 | 4 |
| quadrantChart | 3 | 2 | 2 |
| radar-beta | 2 | 2 | 2 |
| railroad-ebnf-beta | 2 | 1 | 1 |
| requirementDiagram | 4 | 3 | 4 |
| sankey | 2 | 1 | 1 |
| sequenceDiagram | 9 | 9 | 9 |
| stateDiagram-v2 | 19 | 19 | 19 |
| swimlane-beta | 2 | 1 | 1 |
| timeline | 2 | 2 | 2 |
| treemap-beta | 1 | 1 | 1 |
| treeView-beta | 2 | 1 | 1 |
| usecase-beta | 2 | 1 | 1 |
| venn-beta | 1 | 1 | 1 |
| wardley-beta | 2 | 1 | 1 |
| xychart | 4 | 4 | 4 |

The [probe](probe/main.blood) took the median of 31 warm calls on the
[cases.py](cases.py) flowchart chains. At load 8.93, 10.10, 10.08 the
50 and 500 node times were 0.057791 and 0.620500 ms. The final
[qualify.sh](qualify.sh) run at 10.56, 10.33, 10.36 gave 0.060791 and
0.628167 ms. The 500 node cycle took 1.019750 ms. Fixed metrics exclude
native text shaping and painting.

[edits.py](edits.py) ran once per version on the same 200 trees per edit
type. At loads 10.47, 11.37, 10.71 and 10.56, 10.33, 10.36 the medians
of untouched node movement were unchanged. Renames moved them 5.04 points
and leaf additions 10.14 points. The 90th percentiles were 28.8 and 57.6.

### Separate synthetic comparison

I froze 40 generated inputs before changing the renderer. I knew the
templates. I kept their output closed until after qualification. Each of
state, C4, architecture and Git had ten cases. Both versions of Blood
drew all 40 with no measured faults. Pele drew all 40. No judge scored
them. The sheet uses fixed text metrics and alternates light and dark.

The Mac queue ran the comparison once at load 13.17, 11.35, 10.75.
The release probe's `--damage` run used those 40 inputs, the 194 local
inputs and 16 benchmarks. Seed 2519 completed 300,000 cuts and swaps
without a crash. The slowest call took 1.53 ms. The separate
`qualify.sh` run completed 300,000 random and mutated inputs with the
178 local seeds. The slowest call took 18.19 ms. These runs do not
establish a worst case or cover the absent Mermaid fixtures.

## Second routing trial, December 26

I froze [150 public examples](round.tsv) at `56b1e91`. I searched public
Markdown on GitHub for ten diagram headers and selected distinct projects
within each family. I excluded earlier manifest digests and work examples.
Each row includes the revision, URL, fence index and digest. A dash in the license
field means I did not verify it. This sample measures syntax in
public files. It cannot tell us how often readers use each family.

I ran `bash trial.sh .run/native round` once at `814d127` on the Apple M4
Pro, in mac-slot at load 7.23, 10.33, 12.52. I did not reopen individual
held-out drawings. Blood drew four fewer files. One C4 and five flowchart
drawings had measured faults. The checker counted ten shared paths, one
kink and one group membership mismatch. Pele's architecture score is
especially suspect because its SVG places captions outside icon tiles.
See the geometry limits below.

Every row covers 15 frozen sources. The two preference columns count
Blood choices out of six and three separate development pairs per type.
I recorded the choices in `af48a3c` and `00a76ac` before reading each key.

| Family | Blood drawn | Blood clean | Pele drawn | Pele clean | First | Second |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Architecture | 14 | 14 | 15 | 0 | 4 | 1 |
| C4 | 10 | 9 | 15 | 8 | 3 | 1 |
| Class | 14 | 14 | 15 | 10 | 5 | 2 |
| ER | 15 | 15 | 15 | 15 | 4 | 3 |
| Flowchart | 15 | 10 | 14 | 11 | 3 | 0 |
| Git | 11 | 11 | 11 | 5 | 1 | 1 |
| Mind map | 15 | 15 | 14 | 8 | 0 | 1 |
| Requirement | 15 | 15 | 11 | 11 | 1 | 2 |
| Sequence | 15 | 15 | 15 | 15 | 4 | 2 |
| State | 11 | 11 | 14 | 11 | 1 | 1 |
| Total | 135 | 129 | 139 | 94 | 26 | 14 |

### Visual review

I judged the [first 60 pairs](first.txt) before opening their key.
The first sheet job started at load 13.50, 15.31, 14.74. The second
started at 9.10, 10.96, 12.82. I ran `blind.py` once per batch in mac-slot. I picked
Blood 26 times. I preferred Pele for every mind map. The plain underlines
looked like disconnected lines, and a cloud, burst and square all looked
alike. The Git drawings made it hard to follow a cherry-pick. The rows of
properties in requirements lacked a common left edge.

I added distinct topic outlines, removed the underlines and marked
cherry-picks with a dashed path. Requirements now have a header rule
and columns for names and values. I also fixed literal emphasis marks
in state text and a flowchart label.

Each sheet hid the names and used random sides. Each pair shows one
theme, alternating light and dark across each batch. The sheets scale each
drawing to its half of the page. I knew the renderers' styles and had seen
some source material. These are one agent's preferences. They do not
establish a human preference. The blind sets use development cases.
The second batch uses different files. The public trial uses neither batch.

I picked Blood in 14 of the [next 30 pairs](second.txt). I still
preferred Pele's storage shape, spacing at Git forks and grouping in
large C4 diagrams. Its mind maps still had clearer silhouettes.
Blood's requirement values and sequence lifelines were easier to read.
The [key](sides.tsv) lists the file and the side showing Blood in each pair.

See the six comparison sheets for [Git](pictures/fork.png),
[state loops](pictures/loops.png), [C4](pictures/context.png),
[architecture](pictures/architecture.png), [radar](pictures/radar.png)
and [treemap](pictures/treemap.png). Blood is on the left in both themes.

### Measurements

In the table below each cell lists Blood first and Pele second. Figures
are medians over pairs where both returned a drawing and both had a
measurement for that column. The probe uses fixed font metrics. The SVG
reader samples paths and estimates text bounds. A dash means no paired
measurement. The old reader and the probe use different font metrics.
Neither the pictures nor these measurements establish native page fit.

[The script](beauty.py) averages bends, absolute turning in degrees and
length divided by chord over the lines of one drawing. A bend is a run of
turns in one direction exceeding two degrees after simplification to
0.2 points. A straight line has no such bend. Length includes the distance
across label gaps. Crossings count intersecting pairs with a proper crossing.
Area uses thousands of square points. Aspect is width divided by height.
Empty space excludes the union of recognized nodes and label bounds.
Gap is the distance from a label box to its identified line. Offset is
the distance of a parent from the midpoint of two same-rank children with
areas within five percent. Edge ownership, curve sampling and endpoint
matching limit these estimates. Missing SVG classes can hide geometry.

Type | Pairs | Bends | Degrees | Stretch | Straight | Crossings | Area kpt² | W/H | Empty | Gap | Offset
---|---|---|---|---|---|---|---|---|---|---|---
architecture | 14 | 0.00/0.00 | 0.00/0.00 | 1.00/1.00 | 1.00/1.00 | 0.00/0.00 | 149.39/61.78 | 1.40/1.21 | 0.81/0.81 | - | -
c4 | 10 | 2.40/0.30 | 145.42/44.84 | 1.21/1.02 | 0.17/0.75 | 0.00/1.00 | 896.65/604.87 | 0.76/2.40 | 0.75/0.73 | 22.94/4.05 | -
class | 14 | 1.60/1.69 | 107.86/107.62 | 1.15/1.09 | 0.23/0.20 | 0.00/0.00 | 1118.81/683.64 | 1.17/1.09 | 0.64/0.60 | 8.60/0.00 | 0.00/94.44
er | 15 | 1.86/2.19 | 112.60/172.10 | 1.12/1.22 | 0.26/0.12 | 0.50/0.00 | 800.81/688.46 | 1.04/1.02 | 0.66/0.66 | 6.96/0.00 | -
flowchart | 14 | 1.55/1.14 | 107.33/86.39 | 1.10/1.06 | 0.37/0.45 | 0.00/0.00 | 708.91/524.30 | 1.12/1.29 | 0.85/0.81 | 6.80/0.00 | -
git | 11 | 0.71/0.71 | 55.07/51.36 | 1.08/1.03 | 0.65/0.65 | 0.00/0.00 | 271.81/150.02 | 5.05/2.00 | 0.94/0.93 | - | -
mindmap | 14 | 1.79/1.78 | 97.93/94.98 | 1.03/1.04 | 0.11/0.11 | 0.00/0.00 | 530.81/325.32 | 1.79/2.75 | 0.76/0.82 | - | 0.00/0.00
requirement | 11 | 0.00/0.00 | 0.00/0.00 | 1.00/1.00 | 1.00/1.00 | 0.00/0.00 | 121.27/87.67 | 0.93/0.83 | 0.44/0.35 | 20.09/0.00 | -
sequence | 15 | 0.00/0.00 | 0.00/0.00 | 1.00/1.00 | 1.00/1.00 | 0.00/0.00 | 709.66/345.98 | 1.50/1.56 | 0.90/0.85 | 8.80/7.50 | -
state | 10 | 1.69/1.41 | 106.26/110.10 | 1.10/1.11 | 0.43/0.50 | 1.00/0.00 | 351.63/302.12 | 0.59/0.77 | 0.88/0.85 | 9.82/0.00 | -

The area median is larger for Blood in every family. The biggest routing
gap is in C4, where the median drawing has 17% straight connections
against Pele's 75%. The ER drawings have less turning but more crossings.
The zero median for Git crossings does not rule out individual regressions.

### Coverage and limits

The previous 150 cases now serve as development examples. The probe
draws all 15 architecture and all 15 C4 examples and the 14 requirements
Pele accepts. One C4 case has two shared paths and a small bend.
The new family parsers cover the [specific forms in the README](README.md).
The 33 headers do not establish complete support for any family. The
additional syntaxes have local tests and no independent public sample here.

The word comparison reads each source as a multiset of word tokens.
It counts occurrences missing from the drawing, then checks which of
those the reference also displays. Syntax, aliases, markup, automatic
ticks and repeated labels can affect the counts. The test can miss
text omitted by both renderers, changed punctuation or a word moved to
another node. It cannot prove that no text ever disappears.
On the 128 pairs that both renderers drew in the public trial, it found
no missing source words shown by Pele. The word check reused saved output.
I ran it at load 7.71, 10.15, 12.38 after fixing a Python 3.9 incompatibility.

The second visual pass and development word check exposed a missing Git
title, an inline mind map root, missing front matter titles and skipped
XY categories. I fixed those and added room for wide glyphs in requirement
values at `48d90c6`. The blind and held-out scores above predate that
change. I did not repeat them.

### Final source checks

At `b857382` I corrected a class parser that used an array member's
brackets as the class alias, and kept escaped markup literal in timeline
labels. I ran the following checks once on that source through mac-slot
with 4 GB and a 300 second limit. Load at entry was 8.36, 9.56, 11.63 on
an Apple M4 Pro.

* `../../bloodw check` and `../../bloodw lint` passed. The 76 tests in
  `../../bloodw test -k diagram.` passed, two from cache.
  `geometry_tests.py` and the eight examples passed.
* I built `probe.main` with `../../bloodw build probe.main --release -o .run/native`.
  I ran it on the work, real and trial files from `cases.py`. I used the saved
  Pele output from `bun oracle.mjs` and ran `judge.py work real trial`.
  Blood drew 715 of 720 work examples and 57 of 60 repository examples.
  All 772 drawn examples passed the geometry checks. Eight fell back to
  source. The separate previous trial gave 144 drawn and 137 clean.
* `python3 -B words.py work real trial` still flagged six of the 780 and
  five of the previous 150. They include calendar ticks, markup and
  type names. Full text parity remains open.
* The release probe took 0.076250 ms for the 50-node chain and 0.848167 ms
  for 500. The 500-node cycle took 1.094250 ms. The 5,000-node chain hit
  the statement limit at line 4097 in 0.190625 ms. Each figure is the
  median of 31 warm runs on the flowcharts in `cases.py` and `stress.py`.
* `python3 -B edits.py .run/native` widened one label by one to five
  letters in each of 200 generated trees. The median movement of the
  other centers was 5.04 points, measured as the median of each tree's
  median. The 90th percentile was 28.80 points, with a maximum of 48.
  Only 129 of 200 edited charts fit within 700 points. All four
  directions were explicit.
* I ran `.run/native --fuzz` once on the work files, trial files 0 through
  44, radar and treemap. With seed 2519 it handled 300,000 inputs without
  a crash, accepted 88,515 and took at most 1.461 ms per input.
* I built the PDF reader with the command in `pkg/page/NUMBERS.md`.
  At load 7.48, 9.24, 11.44, `app/alone build app.main --release` and
  `tools/proofs APP window viewer output run` passed on the same source.

### Failures during development

The first direction retry made two class examples and one C4 example
unroutable. I limited it to alternatives that fit the page. Colliding
service positions moved a target above its input. Reserving the whole
split before assigning the next rank fixed the example. The first
architecture sheet used the reserved word service as an ID. I changed
the ID to api. One package test caught a wrong error line after info.
I fixed the line number. I also fixed a shadowed name reported by lint.
The system Python lacks Counter.total. The word check now sums counts.

## Shared routing trial, December 26

**The replacement target remains open.** Blood drew 26 fewer examples
than Pele. Seven of the Blood drawings had measured faults. The checker
counted 43 shared path pairs and three small bends. Pele had 45 flagged
drawings. The SVG checks are particularly uncertain for architecture and
C4, where labels can sit outside the shapes they describe.

I froze [150 public Markdown fences](trial.tsv) at `593a732`, before
rendering them. I searched GitHub code by header and selected 15 distinct
projects per family. I excluded repositories and hashes in the earlier
public manifests and hashes of the 720 work examples. The manifest pins
each revision, fence number and SHA-256. A dash means I did not collect
the license. The split measures variety. It cannot establish popularity.

I ran `bash trial.sh .run/native` once on `f2a7c6a` through mac-slot on
an Apple M4 Pro at load 15.73, 18.28, 18.68. I used 2 GB and a 160-second
limit. I did not inspect individual failures or retune the renderer on this
split. Drawn means the probe or Pele returned a drawing. Clean means the
geometry checks found no fault. This trial did not score semantic parity.

| Family | Cases | Blood drawn | Blood clean | Pele drawn | Pele clean |
| --- | ---: | ---: | ---: | ---: | ---: |
| architecture | 15 | 3 | 2 | 15 | 1 |
| c4 | 15 | 2 | 2 | 15 | 4 |
| class | 15 | 14 | 13 | 14 | 12 |
| er | 15 | 15 | 13 | 13 | 13 |
| flowchart | 15 | 14 | 12 | 15 | 14 |
| git | 15 | 13 | 13 | 13 | 8 |
| mindmap | 15 | 15 | 15 | 15 | 11 |
| requirement | 15 | 12 | 12 | 14 | 13 |
| sequence | 15 | 15 | 15 | 15 | 12 |
| state | 15 | 14 | 13 | 14 | 10 |
| total | 150 | 117 | 110 | 143 | 98 |

### What the checker found before the fixes

I built the six original examples with the probe and renderer at `b0e0616`.
I passed each report to `geometry.native` in one Mac queue run at load
6.43, 10.54, 11.56. The checker found faults in all six.

| Example | Faults in the earlier picture |
| --- | --- |
| activation | Five unprotected headings, three wrong activation endpoints, one short note and one line through text |
| ends | Six wrong activation endpoints |
| bend | One small bend |
| class | One line through text |
| lanes | Four small bends and a shared path |
| queue | One small bend. The separate Queue test also checks which way the edge leaves the box. |

The checker reads the exported strokes, fills and text boxes or Pele SVG.
For flowcharts, it compares containment with the members in Pele's parsed
source when that model is available. It samples curves and estimates text
bounds with Helvetica. It can miss differences in glyphs, clipping, shape
outlines and stroke thickness. Sequence activation checks use Blood's
message IDs. SVG inspection has less information about the target of an
arrow and the ownership of labels. Some newer Pele families use shapes that
the SVG extractor does not classify as nodes or edges. A clean result
means no measured fault. It cannot establish that every source detail
survived or that the reader will accept the image size.

### Picture review

I inspected the 42 pairs in [the gallery list](gallery.txt) in both themes.
These are fixed-metric probe drawings with Blood on the left and Pele on
the right. Pele places the counts closer to the correct relationship in
class 205. Its sequence 165 takes less vertical space. Its colored branches
are easier to follow in mind map 437, and its faces make the highs and lows
easier to scan in journey 801. In Git 375 the two renderers differ on the
labels and symbols for commit types. A clear line does not settle that issue.

The six smaller comparisons show [parallel forks](pictures/fork.png),
[repeat state loops](pictures/loops.png), [C4](pictures/context.png),
[architecture](pictures/architecture.png), [radar](pictures/radar.png) and
[treemap](pictures/treemap.png). Pele keeps the state path straight, keeps
branches on their own rows, draws service icons, and gives a total for each
treemap group. Blood labels the service type and lists the radar values.

### Development and speed

I ran the same checker on 720 work examples and 60 earlier public examples.
The starting tree `095f65a` drew 770 and had 726 clean. Candidate `f2a7c6a`
drew 771 and had 771 clean. Pele drew 773 and had 701 clean. No previously
clean Blood example went missing or gained a measured fault. The dense
class example now needs 5970 by 3670 points, beyond the reader's pixel
budget. The comparison uses the probe and counts that example as drawn.

I used the Mac queue on an Apple M4 Pro. The development pass used
`python3 cases.py work real`, the release probe, `bun oracle.mjs` and
`uv run --python 3.12 judge.py work real`. Baseline scoring started at
load 6.43, 10.54, 11.56 and the final comparison at 21.50, 14.31, 12.01.
The same judge passed all eight local examples on the candidate.

At load 19.50, 14.22, 12.01 I ran `../../bloodw check`, `../../bloodw lint`,
`../../bloodw test -k diagram.` and `geometry_tests.py`. All 58 Blood tests
passed, one from cache. Check and lint were clean. I built the probe with
`../../bloodw build probe.main --release -o .run/native`. The timings are
medians of 31 warm calls with fixed text measurements on the flowcharts in
`cases.py` and `stress.py`, including parsing. The chains took 0.071458 ms
for 50 nodes and 0.789541 ms for 500. The 500-node cycle took 1.128959 ms.
The 5000-node chain stopped at statement 4097 in 0.209750 ms.

I ran `.run/native --fuzz .run/work-*.mmd .run/sheet-{treemap,radar}.mmd`
once with seed 2519. It processed 300,000 inputs, accepted 93,424 and took
at most 15.443 ms per input without a crash. The caps bound individual
parts of the work. They do not prove a maximum time or memory cost.
The app still measures Charter and renders on the picture workers.
The palette proof covered eight themes and the unit test included
mid-gray, white and translucent fills. Series colors and arbitrary text
are outside that proof.

### Still open

The seven layered graph families share placement. Git, mind maps and
block grids still supply their own positions. The solver checks the
emitted paths and searches nearby lanes. It cannot certify every outline,
every near-parallel curve or every marker. It does not guarantee a minimum
crossing count, a 700-point fit or stability after edits that change text
widths. The stability test changes a label without changing its width.

The five new grammars cover subsets. Architecture needs mixed port axes
and junctions. C4 needs more macros. Requirements need forward references.
Radar needs named values and more options. Treemap needs deeper nesting.
Journey still requires whole scores from one to five. The other eleven
Pele families and ZenUML remain open. The current Pele package lists no
ZenUML family.

### App and failures

At load 29.44, 16.50, 12.85 I ran `app/alone build app.main --release`,
`python3 -B app/proof/themes.py` and `tools/proofs APP window viewer output run`.
The output proof needed the missing PDF reader. I compiled
`app/proof/read_pdf.m` with the command in `pkg/page/NUMBERS.md` and ran
all four proofs again at 15.73, 18.28, 18.68. All four passed. These
exercise the release binary. The comparison pictures use the probe.

The first route test rejected a valid shared Git exit. The first fix
also allowed unrelated lines sharing one point. The solver now requires
the same port and direction for that exception. The first example script
copied only the six original files and missed the two later fixtures.
I copied all eight and reran the check. The gallery script needed
`sh gallery.sh`. Pele rejected an unquoted type in a separate requirement
example. Quoting it fixed the comparison. The eight-theme proof checks
the page palette. The separate diagram tests use those eight backgrounds,
text colors and node fills.

## Stroke checks on the work and repository files

The new judge found the return line from "Show error message" through the box and text of "Order confirmed" in work flowchart 17. It also found two small bends. Pele had none of those faults there. At `05d8108`, flowchart 17 and states 265 and 266 all scored clean in Blood. On the 60 repository sources alone, Blood went from 45 clean to 51, against 54 for Pele.

| Renderer | Drawn | Clean | Through node | Through text | Shared path | Text overlaps | Overflow | Detached head | Kink | Outside |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Blood before | 770 | 654 | 38 | 87 | 246 | 0 | 0 | 1 | 83 | 0 |
| Blood after | 770 | 722 | 13 | 50 | 65 | 0 | 0 | 1 | 25 | 0 |
| Pele | 773 | 703 | 3 | 43 | 64 | 8 | 1 | 34 | 6 | 0 |

I ran the probe and oracle on the same 720 work and 60 repository sources, then ran `uv run --python 3.12 judge.py work real` once in the Mac queue. The baseline used the drawing code from `af2b2f7` with extra probe fields and message IDs. Load averages were 7.50, 8.78, 9.19 for rendering and 14.17, 9.44, 9.23 for scoring. Clean counts only drawings with no measured faults. The text and connection checks below are separate.

The judge samples curves, checks node interiors with half a point of clearance and measures text with Helvetica at the sheet font size. It counts each pair of paths sharing more than four points, each label pair with more than one square point of overlap and each bent path with 0.4 to 8 points of sideways travel over at least 12 points. A line through a word in a box counts twice.

These are estimates. The text rectangles omit glyph overhang and font substitution. A curve can leave and return to its sampled path between samples. The overlap check misses nearly coincident paths. Blood checks normal arrow tips against the expected outline. Pele checks triangular tips against nearby outlines, including life lines. Other markers, arbitrary SVG styling, stroke thickness in Pele and ungrouped decorative rules have incomplete coverage. A clean score does not guarantee a faithful diagram.

## Fresh repository trial

I committed [150 fences](fresh.tsv) at `d386e42` before running either renderer. Each row records the repository, GitHub license identifier, commit URL, fence index and SHA-256. The collector searched public Markdown by type and took distinct repositories and content hashes outside [the earlier list](repositories.tsv). It capped each family at 12. This sample measures variety. It cannot estimate market share.

I scored `05d810882f22b55977510f8c442a2337f58dbe4c` once on the M4 Pro in the Mac queue at load averages 6.05, 6.54, 7.48. I used `python3 cases.py fresh`, then `bun oracle.mjs .run/fresh-*.mmd`, `.run/compare .run/fresh-*.mmd` and `uv run --python 3.12 judge.py fresh`. I did not inspect individual results or tune on this split. Drawn means the fixed-metric probe or Pele returned without error. The reader can still reject oversized pictures.

| Type | Sources | Blood drawn | Blood clean | Pele drawn | Pele clean |
| --- | ---: | ---: | ---: | ---: | ---: |
| class | 12 | 12 | 11 | 12 | 10 |
| er | 12 | 12 | 11 | 11 | 9 |
| flowchart | 12 | 12 | 6 | 11 | 9 |
| gantt | 12 | 11 | 11 | 12 | 12 |
| git | 12 | 12 | 11 | 12 | 5 |
| journey | 12 | 10 | 10 | 11 | 11 |
| kanban | 1 | 0 | 0 | 1 | 1 |
| mindmap | 12 | 12 | 12 | 11 | 9 |
| packet | 1 | 0 | 0 | 1 | 1 |
| pie | 12 | 12 | 12 | 12 | 12 |
| quadrant | 6 | 6 | 6 | 6 | 5 |
| requirement | 1 | 0 | 0 | 0 | 0 |
| sankey | 4 | 0 | 0 | 4 | 4 |
| sequence | 12 | 12 | 11 | 12 | 10 |
| state | 12 | 12 | 8 | 12 | 6 |
| timeline | 5 | 5 | 5 | 5 | 5 |
| xy | 12 | 12 | 12 | 12 | 12 |
| total | 150 | 140 | 126 | 145 | 121 |

Blood had 17 node crossings, 61 text crossings, 31 shared paths and 9 kinks. Pele had 21 text crossings, 33 shared paths, 10 kinks, 4 detached heads and 12 label overlaps. The separate comparison of acceptance, text, connections and chart data returned 122 matches. That includes joint rejections. It does not prove semantic parity.

## Work examples and limits

I counted 226 Mermaid fences in the 57 distinct Markdown URLs in the earlier repository manifest, once at load 4.74, 6.30, 7.91. Among the missing families I found three journeys and one block diagram. Both now support a subset. Journey draws scores 1 through 5 and lists people under each task. Block draws explicit grids and single-column stacks. Styles, links between blocks and other shapes are outside that grammar. The repository grid with styling still falls back. No block diagrams appeared in the blind split.

The remaining 19 families are architecture, C4, Cynefin, event modeling, agent flow, info, Ishikawa, kanban, packet, radar, railroad, requirement, Sankey, swimlane, tree view, treemap, use case, Venn and Wardley. Some accepted diagrams in existing families still differ from Pele. In particular, Git rejects duplicate commit IDs to avoid losing commits. The Gantt comparison cannot independently check a forward dependency yet.

The 45 old label pairs are consistent with three sets of six coincident vertical markers in used Gantt example 64. The earlier row placement already separated them. I added a regression for all 18 labels. The used 144 examples yielded 135 clean Blood drawings and 126 clean Pele drawings on the final run.

I inspected three examples per supported family in both themes. Blood is on the left in [flowchart 17](pictures/flowchart.png), [states 265 and 266](pictures/state.png), [Git 379](pictures/git.png) and [the two new families](pictures/new.png). Pele's return paths take less space in flowchart 17. Its class multiplicities and deep mind map branches are easier to follow. Blood still shares paths in dense Git histories. Nested groups and ER and sequence text crossings need more work. The journey comparison favors direct names for identifying people, but Pele's faces make scores easier to scan.

The [native reader](pictures/native.png) shows the single-fill diamond and theme-colored activation bar. The CoreGraphics adapter has 97 lines. I checked the reader's chart page and both new types in light and dark. The app proof matched 13 lines. All eight palette checks passed, with minimum tested contrast 4.511. They do not cover every custom fill or chart series. I ran `app/alone build app.main --release`, `app/proof/run`, `app/proof/compare.py` for charts and `app/proof/themes.py` on the final code at load 7.09, 6.76, 7.57.

## Final checks

The Mac queue ran `bloodw check`, `bloodw lint`, `bloodw test -k diagram.`, `geometry_tests.py`, `qualify.sh` and `compare.sh` on the candidate above. The last pass started at load 8.51, 6.95, 7.67. All 42 diagram tests passed, one from cache. Both Python geometry checks passed. The comparison started at 8.31, 6.93, 7.66.

The median of 31 warm release calls to parse and lay out the generated flowchart chains was 0.067208 ms for 50 nodes and 0.718500 ms for 500. The 50-node maximum was 0.112208 ms. The 500-node cycle peaked at 1.103 ms. The four oversized inputs hit the stated caps. The fuzz probe ran once with seed 2519 and completed 300,000 inputs without a crash. It accepted 93,084 and peaked at 1.564 ms. This does not establish a worst-case memory bound.

## Previous comparison

Candidate `daadc30fdc9c174d34ef00f2e85d1233fab50626` matched Pele on 119 of 144 held-out examples, 51 of 60 repository examples and 670 of 716 work examples. The targets were 90% for each type and 95% overall.

| Type | Held out | Repositories | Work | Without joining | Blood ms | Pele ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| flowchart | 8/12 | 5/5 | 166/173 | 147/173 | 0.0643 | 0.2918 |
| sequence | 12/12 | 5/5 | 66/68 | 56/68 | 0.0072 | 0.0637 |
| class | 11/12 | 3/5 | 64/67 | 58/67 | 0.0187 | 0.1394 |
| state | 7/12 | 4/5 | 50/51 | 38/51 | 0.0142 | 0.0813 |
| er | 12/12 | 5/5 | 50/53 | 49/53 | 0.0192 | 0.1197 |
| gantt | 6/12 | 2/5 | 36/43 | 34/43 | 0.0151 | 0.0780 |
| pie | 12/12 | 5/5 | 29/33 | 29/33 | 0.0090 | 0.0445 |
| git | 9/12 | 5/5 | 65/67 | 63/67 | 0.0073 | 0.0510 |
| mindmap | 9/12 | 4/5 | 42/45 | 33/45 | 0.0081 | 0.0301 |
| timeline | 12/12 | 5/5 | 37/44 | 30/44 | 0.0065 | 0.0386 |
| quadrant | 11/12 | 5/5 | 29/33 | 29/33 | 0.0080 | 0.0330 |
| xy | 10/12 | 3/5 | 36/39 | 36/39 | 0.0033 | 0.0524 |

## Method

The original 360 Mermaid files and all local fixtures are work data. The local extractor reads literal strings and fences. It cannot guarantee coverage of generated test inputs. Four work examples outside the twelve types are excluded from the table.

The held set uses 140 previously unused Mermaid fixtures, sorted by SHA-256 of the path and selected before reading. Only eight unused quadrant fixtures were available. Four additional quadrant diagrams came from the repository search. A script screened those Markdown files for diagram fences and computed hashes before assigning them by URL hash. I did not inspect those four diagrams or tune on them. The 60 separate repository examples were visible during development. They are a practical check, not a second blind test. Each type uses five different repositories with MIT or Apache-2.0 licenses according to GitHub metadata. The search excluded common demo and fixture paths. The manifest pins each file revision and records the digest of the extracted bytes.

See [Mermaid sources](sources.txt), [repository sources](repositories.tsv), [work](work.tsv), [held](held.tsv) and [repository results](real.tsv). The held set was scored once. I did not inspect individual held-out failures.

## Judge

A match requires the same accept or reject decision. Accepted sources also need matching visible text and connections, plus chart values where applicable. Unverified examples count as misses. The work columns compare the normal judge with a run that disables line joining. Prior rules join wrapped SVG lines and native text within the owning node, edge, actor, message or topic. For class and ER, that includes cells within one owner. Chart tick differences still count.

This run includes class note edges, ER cluster endpoints and groups keyed by their SVG IDs. An invisible duplicate text stroke around a flowchart group title counts only once. The Gantt judge checks vertical markers by task ID and label separately from bars. It computes dates from Pele's parsed calendar and raw tasks, including clock values, years and Unix timestamps. Exclusion counting begins on the day after the start and includes the finish. It does not infer dates from pixel positions. The judge can miss swaps between parallel edges with identical endpoints, and some chart labels still use sets.

## Picture review

The previous sheets used three working examples per type in both themes, with Blood on the left and Pele on the right. [Gallery indices](gallery.txt) identify each working example. They use fixed measurements, static SVG, resvg and resolved theme colors. The review covers those examples only. It does not establish native editor rendering.

### Review of the current sheets

| Type | Judgment | Reason |
| --- | --- | --- |
| Flowchart | equal | Decision labels clear the tips, though the return lanes take extra space. |
| Sequence | better | The numbers stay legible on activation bars and the frame starts at the participating actor. |
| Class | equal | Cart now sits beside Order. The members have separate compartments, but relation ends still crowd together. |
| State | equal | Notes stay on the specified side and leave the main transition straight. Concurrent regions remain wide. |
| ER | better | The quieter types and striped rows make attributes easier to follow across the table. |
| Gantt | equal | The four-point fit rule keeps short task names inside, but calendar labels are dense. |
| Pie | better | Small percentages have a separate legend column, so they no longer crowd the rim. |
| Git | equal | Horizontal text is easier to read. Parallel columns help, though long tags still cost space. |
| Mind map | equal | Width-aware balancing keeps the deep example within Pele's width, with more height for wrapped text. |
| Timeline | equal | Section and period colors make groups clear. Long rows still require scaling. |
| Quadrant | equal | Horizontal axes use more side space but keep the arrows readable without turning the labels. |
| XY | equal | The right legend and full-height axes help. Thin lines lose contrast over some bars. |

### Changes after the blind run

Commit `a7371e47c2b6e4551668513d04c995dab60a39a4` includes a further visual pass on Git, state, mind map and Gantt. The headless renderer now uses Inter for text with long right arrows on both sides of the sheets. The deep mind map measures 1016.8 points wide, down from 1581.6. The sheet judgments above refer to the historical files. The table at the top and the held-out geometry below refer to the earlier frozen candidate. I did not reopen the held-out data. On the follow-up the judge returned the same work and repository scores, with no measured geometry violations in those two sets. I checked both "literature review" and "chilling" against the measured bar extents. The latter measured 76.8 points inside an 84.82-point bar.

[Follow-up receipts](followup.txt) cover 29 tests, the release build, benchmarks, stress cases, 300000 additional fuzz inputs and both unblinded sets. The maximum fuzz time was 1.57925 ms. The three flowchart medians were 0.0155, 0.0648 and 0.6993 ms on the same machine. This follow-up does not establish that the 45 held-out label overlaps were repaired.

## Geometry

| Check | Work | Held out | Repositories |
| --- | ---: | ---: | ---: |
| drawings | 713 | 141 | 58 |
| node overlaps | 0 | 0 | 0 |
| label overlaps | 0 | 45 | 0 |
| outside | 0 | 0 | 0 |
| text outside node | 0 | 0 | 0 |
| label on node | 0 | 0 | 0 |
| Pele rectangles | 1096 | 252 | 186 |
| Pele overlaps | 0 | 0 | 0 |
| checked ends | 3220 | 674 | 580 |
| off border | 0 | 0 | 0 |
| Pele drawings checked | 330 | 58 | 25 |
| Pele outside | 0 | 0 | 0 |

The checks use graph node bounds, text boxes, path endpoints within half a point of each outline and canvas bounds. They skip endpoints on containers and do not check glyph outlines, stroke thickness or every possible curve crossing. The Pele subset covers translated node rectangles only.

## Timing and robustness

The Mac queue ran on an Apple M4 Pro. Load averages at entry were 4.03 4.27 5.22. Each time is the median of 31 warm calls in milliseconds. The first table uses a 50-node flowchart and 12 entries per other type. XY has two series of 12 points. Blood parses and lays out with fixed text metrics. Pele also serializes SVG. Neither timing includes page display.

| Flowchart nodes | Blood ms | Pele ms | Limit ms |
| --- | ---: | ---: | ---: |
| 10 | 0.0118 | 0.1095 | 0.1 |
| 50 | 0.0643 | 0.2918 | 0.5 |
| 500 | 0.6726 | 2.0680 | 5 |

The built probe used seed 2519, 100,000 random byte strings and 200,000 mutated work examples. It ran 300000 cases, 94207 accepted, 0 over 50 ms, max 1611458 ns. The stress cases ran 31 times each with a 50 ms target. The 500-node cycle rendered. The 4,096-level input hit the statement cap and the 100-level input hit the nesting cap. The parser rejected a 200,000-byte label and 100,000 lines at its input limits.

| Stress case | Maximum ms |
| --- | ---: |
| cycle | 0.7771 |
| depth | 0.2176 |
| label | 0.0183 |
| lines | 0.3661 |
| nesting | 0.0382 |

See [receipts](receipts.txt) for the load, tests, timings and score breakdown. [README](README.md) lists the commands and remaining implementation gaps.

## Activation bars and edge routing

I ran `./examples.sh` in pkg/diagram through mac-slot with 4 GB and 160 seconds.
The original renderer failed all six examples at load 5.76, 6.08, 6.96.
The final pass at load 6.41, 6.08, 6.71 found no faults in those six.
The checks include unnumbered lines, self calls, nested bars, frame backgrounds,
a short note over two actors, a return through two groups, parallel relations
and a small bend next to an edge label. A separate test checks rank alignment.

I compared the old reader on the left and the release app on the right in
both appearances for all six files. I used spikes/page/reference.ts and
`--headless-render` at 760 by 760 with each example in a Mermaid fence.
See [the sequence](pictures/activation.png) and [the return](pictures/queue.png).
The first class fix put the count closer to the other line. The next pass
moved it to the outside of its own line. I also separated turns into the
group margin. The old app has more room between parallel exits and less
vertical space between messages.

These are regression examples. They do not update the blind scores above.
The probe uses fixed text metrics. The heading check assumes that unassigned
sequence labels belong to frames. The new path check also counts more than
12 points within half a point of another path, even at shared ends. Complex
groups, crowded endpoints and very deep nesting can still cause collisions.

## Packet, Kanban and Sankey

The [manifest](new.tsv) at 2fbb06d pins 33 public Markdown fences by
revision, fence number and SHA-256. The search selected one fence per
repository and excluded earlier repository samples. The first scoring
script stopped when Pele identified a mind map containing the word
Sankey. The [corrected script](score_new.py) counts that separately.

| Family | Cases | Pele accepted | Blood drew | Data matched |
|---|---:|---:|---:|---:|
| Packet | 25 | 22 | 21 | 21 |
| Kanban | 4 | 4 | 2 | 2 |
| Sankey | 3 | 3 | 3 | 3 |

Run `python3 -B pkg/diagram/score_new.py PROBE` from blood with the release
diagram probe under mac-slot. One pass at load 6.86, 8.83, 9.60 gave these
counts. The judge compares field labels and bit ranges, column and card
order and IDs, and flow endpoints and weights. It does not check pixel
geometry. I added the missing card counts and node totals after viewing
[the board](pictures/board.png) and [the flows](pictures/flows.png).
The repeat on the same data at load 9.93, 9.21, 9.67 gave the same counts.

The old reader is on the left. I checked both themes at 760 by 760 with
the old reference driver and the release app's headless renderer.
[Packet](pictures/fields.png) puts the title above the fields in Blood.
Pele uses less space and aligns terminal Sankey nodes on the right.
Blood requires contiguous fields in 32-bit rows, two levels of plain
cards and positive flows between adjacent stages. Other syntax can fall
back to source. Sixteen of the original 33 families remain unsupported.

The [ownership](pictures/ownership.png) and [nested loop](pictures/nested.png)
examples each failed a new test before f50043d. Both passed after it.
The second count clears its curve and both sides of the loop are inset.
Pele still keeps the count nearer the endpoint.
