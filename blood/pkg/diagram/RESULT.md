# Native diagram results

Candidate `25c5596` matched Pele on 103 of 144 new held-out files and 492 of 572 working examples in the twelve requested types. Only state, pie, mind map, timeline and quadrant reached 90%. Overall agreement was 71.5%, below the 95% target.

| Type | Held out | Work | Work without joining | Blood ms | Pele ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| flowchart | 9/12 | 154/161 | 135/161 | 0.0601 | 0.3180 |
| sequence | 10/12 | 56/56 | 49/56 | 0.0092 | 0.0567 |
| class | 7/12 | 47/55 | 46/55 | 0.0197 | 0.1416 |
| state | 11/12 | 37/39 | 31/39 | 0.0135 | 0.0776 |
| er | 7/12 | 35/41 | 34/41 | 0.0207 | 0.1193 |
| gantt | 3/12 | 12/31 | 12/31 | 0.0100 | 0.0677 |
| pie | 11/12 | 18/21 | 18/21 | 0.0116 | 0.0397 |
| git | 8/12 | 47/55 | 46/55 | 0.0103 | 0.0480 |
| mindmap | 11/12 | 31/33 | 26/33 | 0.0103 | 0.0404 |
| timeline | 12/12 | 25/32 | 22/32 | 0.0092 | 0.0391 |
| quadrant | 12/12 | 17/21 | 17/21 | 0.0116 | 0.0352 |
| xy | 2/12 | 13/27 | 13/27 | 0.0043 | 0.0509 |

## How to read the scores

The original 216 Mermaid files and all extracted local fixtures moved into the work set. The new split takes the first 12 previously unused Mermaid end-to-end fixture paths per type after sorting by SHA-256 of the path. [The manifest](sources.txt) was frozen before fetching any new file. [The fetcher](sources.py) uses raw.githubusercontent.com at Mermaid revision `ef22d26f0e006097633e95145c004f625708b6da`. The local extractor reads literal strings and fences. It cannot establish exhaustive coverage of generated test sources. Four work examples outside the twelve types are excluded from the table. See [work](work.tsv) and [held out](held.tsv) for the input paths and scoring categories. The held-out run was scored once. I did not inspect its individual misses.

A match requires the same accept or reject decision. For accepted sources the judge compares visible text and connections, plus chart values where the model exposes them. Unverified examples count as misses. For Gantt the reference dates are calculated from Pele's parsed tasks and calendar directives. They are not measured from bar pixels.

Joining text within an owner raised the working score from 449/572 to 492/572. The table gives the counts for each type with and without that rule. The following rules change how the judge reads visible labels.

* Flowchart, class, state and ER compare text within each node and endpoint pair. They join native runs and SVG lines in reading order within that owner. The class and ER rule also joins adjacent cells. Each row shows the count before and after the combined rule.
* Sequence groups the actor header and footer by actor and checks message and note labels by event. SVG spans on new baselines get a space. The same normalization applies to frame labels. The counts include both directions of the comparison.
* Git compares commit groups and branch labels. Mind map compares text by topic and checks parent links. Each joins wrapped runs within an owner.
* The other types use the SVG baseline rule and retain checks on the chart values. Tick and percentage differences still count as misses. No general exemption for generated labels was applied.

The judge can miss a swap between parallel edges with the same endpoints. Composite group titles and some chart labels still use text sets. Class cardinalities rely partly on the Pele model. These checks cannot establish full ownership for every visible word.

## Picture review

[The sheets](pictures) compare three work cases per type, Blood left and Pele right, in light and dark themes. [The selection](gallery.txt) uses zero-based work indices. The comparison renders static SVG with resvg and substitutes the light or dark palette for Pele's CSS variables. The page adapter still needs to apply the vertical XY title rotation. These are headless comparisons, not a native editor test.

I would keep Pele as the visual reference. Flowchart branch labels and sequence frames read more clearly than in round one, but cycles and actor details still lag. Class and ER remain wide. State notes and concurrent regions need better placement. Gantt labels still need calendar and alignment work. XY and quadrant need better axis handling. Tiny pie percentages crowd together. Git bends cross labels on some merges. Mind map labels can spread too far apart. Timeline cards can make the row too wide. I cannot call any whole sheet a consistent visual win.


## Geometry

| Check | Work | Held out |
| --- | ---: | ---: |
| drawings | 565 | 141 |
| node overlaps | 0 | 0 |
| label overlaps | 1 | 1 |
| outside | 0 | 0 |
| text outside node | 0 | 0 |
| label on node | 0 | 0 |
| Pele rectangles | 865 | 231 |
| Pele overlaps | 0 | 0 |
| checked ends | 2459 | 709 |
| off border | 0 | 0 |
| Pele drawings checked | 272 | 58 |
| Pele outside | 0 | 0 |

The program checks rectangular graph nodes, text boxes, graph endpoints within half a point of the outline, and page bounds. It skips endpoints on subgraph containers. It does not check glyph outlines, the width of a stroke, actual pixel contrast or every sequence and chart shape. The Pele subset covers translated node rectangles only.

## Timing and robustness

The queue ran on an Apple M4 Pro. Load averages at the start were 9.79 8.41 7.97. Each timing is the median of 31 warm calls in milliseconds. The main table uses a 50-node flowchart and 12 entries per other type. XY has two series of 12 points. Blood parses and lays out with fixed text metrics. The Pele render call also serializes SVG. These measurements do not include page display.

| Flowchart nodes | Blood ms | Pele ms | Limit ms |
| --- | ---: | ---: | ---: |
| 10 | 0.0122 | 0.1051 | 0.1 |
| 50 | 0.0601 | 0.3180 | 0.5 |
| 500 | 0.6151 | 2.0419 | 5 |

The built probe used seed 2519, 100,000 random strings and 200,000 mutations of working examples. It accepted 86,945 of the 300,000 inputs. No run crashed or exceeded 50 ms. The longest took 0.633 ms. The stress cases ran 31 times each with a 50 ms target. The 500-node cycle rendered. The 4,096-level input hit the statement cap and the 100-level input hit the nesting cap. The parser rejected a 200,000-byte label and 100,000 lines at the input limits.

| Stress case | Maximum ms |
| --- | ---: |
| cycle | 0.8281 |
| depth | 0.2115 |
| label | 0.0423 |
| lines | 0.3709 |
| nesting | 0.0287 |

See [receipts](receipts.txt) for the load, test count, timings, error paths and comparison counts. [README](README.md) lists the queue commands and remaining implementation gaps.
