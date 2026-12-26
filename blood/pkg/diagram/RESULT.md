# Native diagram results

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
