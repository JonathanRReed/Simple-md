# Native diagram results

## Stroke checks on the work and repository files

The new judge found the return line from "Show error message" through the box and text of "Order confirmed" in work flowchart 17. It also found two small bends. Pele had none of those faults there.

| Renderer | Drawn | Clean | Through node | Through text | Shared path | Text overlaps | Overflow | Detached head | Kink | Outside |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Blood before | 770 | 654 | 38 | 87 | 246 | 0 | 0 | 1 | 83 | 0 |
| Pele | 773 | 703 | 3 | 43 | 64 | 8 | 1 | 34 | 6 | 0 |

I ran the probe and oracle on the same 720 work and 60 repository sources, then ran `uv run --python 3.12 judge.py work real` once in the Mac queue. The baseline used the drawing code from `af2b2f7` with extra probe fields and message IDs. Load averages were 7.50, 8.78, 9.19 for rendering and 14.17, 9.44, 9.23 for scoring. Clean counts only drawings with no measured faults. The text and connection checks below are separate.

The judge samples curves, checks node interiors with half a point of clearance and measures text with Helvetica at the sheet font size. It counts each pair of paths sharing more than four points, each label pair with more than one square point of overlap and each bent path with 0.4 to 8 points of sideways travel over at least 12 points. A line through a word in a box counts twice.

These are estimates. The text rectangles omit glyph overhang and font substitution. A curve can leave and return to its sampled path between samples. The overlap check misses nearly coincident paths. Blood checks normal arrow tips against the expected outline. Pele checks triangular tips against nearby outlines, including life lines. Other markers, arbitrary SVG styling, stroke thickness in Pele and ungrouped decorative rules have incomplete coverage. A clean score does not guarantee a faithful diagram.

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

The sheets under [pictures](pictures) use three working examples per type, in both themes, with Blood on the left and Pele on the right. [Gallery indices](gallery.txt) identify each working example. They use fixed measurements, static SVG, resvg and resolved theme colors. The review covers those examples only. It does not establish native editor rendering.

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

Commit `a7371e47c2b6e4551668513d04c995dab60a39a4` includes a further visual pass on Git, state, mind map and Gantt. The headless renderer now uses Inter for text with long right arrows on both sides of the sheets. The deep mind map measures 1016.8 points wide, down from 1581.6. The sheet judgments above refer to these latest files. The table at the top and the held-out geometry below refer to the earlier frozen candidate. I did not reopen the held-out data. On the follow-up the judge returned the same work and repository scores, with no measured geometry violations in those two sets. I checked both "literature review" and "chilling" against the measured bar extents. The latter measured 76.8 points inside an 84.82-point bar.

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
