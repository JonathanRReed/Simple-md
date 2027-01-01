# Positions after edits

A source position counts UTF-8 bytes. Page positions also count the footnotes displayed after the document. Shown positions count bytes within one rendered block. The tables describe an insertion at the first byte. A deletion that removes the target drops its control. Undo and redo use the same rules.

## Page state

| Stored value | Edit before | Edit inside | Insert at first byte |
| --- | --- | --- | --- |
| Page length, index bytes, chunk totals, entry lengths and flags | Shift later starts via prefix sums | Resize or replace affected entries | Parse the boundary again |
| First entry and vertical offset | Follow the source under the top line | Map the reading anchor and restore its distance | Follow the original text |
| Moved footnote place and source | Shift both, including the change in document length | Resize the visible copy or rebuild the note order | Resolve the note again |
| Collapsed section body and end | Follow the heading and body together | Shift the end for ordinary typing. Check the outline again for structural changes | Keep inserted body text hidden |
| Flipped metadata, details, diagrams and component disclosures | Move opening byte | Retain a surviving opener | Follow opener after inserted bytes |
| Table focus, disclosure focus, wrapped fences and horizontal scroll keys | Move the source key | Keep the surviving block and column, clamp scroll on use | Follow the original byte |
| Copy confirmation | Subtract one, move, add one | Keep surviving target | Follow original byte. Zero means none |
| Sorted column and joined table slices | Restore slices and clear sort | Same | Same |
| Table width cache, list and item number cache | Forget keys | Same | Same |
| Held image start and stop | Release the image and drop its layout | Move the stop for one strictly interior edit. Otherwise release both | Release both |
| Revealed link, picked selection, search matches and current match | Clear for the new revision | Same | Same |
| Changed span, mark index, block and word matches, removal anchor and replacement range | Clear and drop layouts with injected deletions | Same | Same |
| Chart source plus appearance, web image URL and token, folder and path | Content keys stay valid | New content selects its own key | Same |
| Link and footnote definitions, reference keys and order | Shift reference positions, keep label keys | Recheck changed labels and dependent blocks | Parse the affected definition or reference |
| HTML marks, fold start, body and end, alignment and hidden ranges | Move marks and rebuild regions | Survey changed markup | Recompute boundaries |

Deleting a heading or joining it to the one above can leave the body at a valid section boundary. The old fold belongs to the second heading. The first heading must stay open if it was open before the edit.

## Retained blocks

| Stored value | Edit before | Edit inside | Insert at first byte |
| --- | --- | --- | --- |
| Block index, source and page start | Shift by block, source and displayed length changes | Rebuild touched block | Parse boundary again |
| Current and adjacent leaves, ancestor and print frames, list items and task anchors | Move starts and finite ends | Rebuild affected sides and check spacing signature | Recompute context |
| Source map starts, scroll areas, cell boxes and table cell sources | Move absolute bytes | Rebuild affected runs | Rebuild affected block |
| Card key, summary fold, code and math copy, wrap, sort and return targets | Move absolute bytes | Rebuild affected controls | Rebuild affected block |
| HTML list start | Move opening byte plus one, preserving zero | Reparse HTML | Reparse HTML |
| Shown text, styles, rows, links, item and picture offsets, expressions, details, pieces, cells, chart labels and deletion runs | Keep local offsets | Rebuild changed block | Rebuild changed block |
| URL, title, caption, definition keys, note number, picture candidates, formula source and labels | Keep content | Recompute from source or changed definition | Reparse changed block |

The maximum unsigned offset means an unbounded leaf end or an absent cell source. Task controls and accessibility IDs come from the current frames and block positions. A pinned header uses the current table start. Display rectangles, row indices, shaping handles, counters and pointer coordinates have no source offsets.

## MDX

A plain Live edit can shift a later component through the old and new paragraph ends. Lookups convert between stored and current positions. A structural edit rebuilds the index, including an edit at the start of a tag. Returning to Read restores compact components. A single-line expression still has an end when there are no component frames. An ordinary code fence outside a component contributes no MDX boundary.

- Source keys cover cuts, declaration and markup ends, diagnostics, frame start, body, end, closing boundary and summary, panel positions, caption title, icon and description spans.
- The same scan supplies multiline token bounds, silent regions, directive ends, heading steps, card grid parts, tables, captions, replacements, template and include positions, lengths and closing tags.
- Frame parents, groups, panel numbers, selected tab and focus are indices. Module names, files, constants, picture and import names, URLs, literal data and tab triggers use text keys. Rebuilding checks the import binding, named export and literal variables before reusing a preview. The substitution result belongs to that preview.

The test in `position_tests.blood` lists the retained fields. When a field changes, record its rule here and compare its effect with an independently read page. The test compares visible results for caches whose contents depend on which blocks the reader has visited.

The tests in `retained_tests.blood` check what stays on screen when a held image goes away, the reader is partway through the second endnote or a sorted table splits back into rows. They also check which heading owns a fold. The generator in `retained_fuzz_tests.blood` compares click results and accessibility targets after changing views, typing twice before drawing and editing several places at once. Half the documents omit endnotes and HTML regions so those features cannot force a full layout.

## Verification

On the Mac, all three reviewer tests failed at `f3ce664b`. All 294 page tests passed at `61999903` with the verdict cache off. The new test runs 96 cases with an edit, undo and redo in each. It compares the retained page with a new parse and recreates the controls from the edited text.

I ran `../../bloodw test -k 'page.Retained page positions'` from the page package in a separate copy. The unchanged copy passed. Each row below changes only one thing.

| Change | First failure |
| --- | --- |
| Map the first body byte with `.After` | Case 9, edit, collapsed ranges differ |
| Skip the update to `facts.flipped` | Case 0, edit, open diagram keys differ |
| Skip the update to `Piece.list_start` | Case 0, edit, the retained block differs |
| Add an untracked field to `Piece` | The declaration check names `Piece` before the first edit |
