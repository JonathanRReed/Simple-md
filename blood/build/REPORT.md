# Editing and proof audit

## The command palette can change the document behind it

High risk. Open a note containing `Keep`, select the word, open the palette and type `Bold`. Dispatch Cut, Paste or Bold while the palette still shows its one result. The note should still say `Keep`. In all three editors, Cut emptied the note, Paste replaced it with the private clipboard's `other`, and Bold produced `**Keep**`. The shortest headless proof is `app/proof/fault_panel.py`. It calls command dispatch directly. I reproduced the change in a native Source window too. Select all, press Command+Shift+P, type Bold, then press Command+B. The assertion that the document still says Keep failed. That proof ran as `night_shortcut.py` and is committed unchanged as `app/proof/fault_shortcut.py`.

`app/proof/fault_panel_matrix.py` found 144 cases where the source changed out of 221 generated cases. All raw key sequences left the text alone. Those packets bypass the Mac menu shortcut lookup. The failures came from dispatching the menu commands directly.

| Where | What changed behind the panel |
|---|---|
| Source, Live Preview and Side by Side | Cut, Paste, Bold, Comment, Toggle Task and Undo all reached the editor from the palette, Open Quickly, Tasks, Outline, tabs, folder and local link results. |
| Image viewer in Live and split | The same commands reached the document except Toggle Task. This fixture had no task. |
| Read | Toggle Task changed the selected task behind all seven panels and Find. |

The headless results show what happens when the app receives a command. For Bold, I tested synthetic AppKit keystrokes in the palette and Find. Find kept the text intact. I did not try every native key equivalent, system sheet, context menu, settings control or input method.

## Cut used to delete the selection after a clipboard failure

High risk, fixed on this branch. Select the character 猫 in `a猫b`. Put `old` on the private clipboard, refuse its next write and Cut. I expected the original text and selection. All three editors left only `ab` while the clipboard still said `old`. Undo was available, but pasting elsewhere could no longer recover the selection.

`app/proof/fault_cut.py` failed on each refusal in `4c8556c8`. The three successful Cut and Undo controls passed. The one-line guard in `c2c06d03` stops the deletion and reports a refused clipboard write. All six cases passed after rebuilding. I simulated refusal and did not use the system clipboard. The guard also reports a failed Copy without changing the document.

## List bullets touch the preview divider

Low risk, still open. Render `- Steady` and `- Fast` on separate lines in Side by Side, 470 points wide, 160% zoom, light high contrast. Both bullets should be whole inside the preview. Their left edges are cut off against the divider. The first ink touches the edge at 470 points and has 38.5 points of clearance at 1,180. Run `app/proof/fault_split_bullets.py` against the executable. See [the 2x render](night-review/2-8.png).

I inspected ten generated documents in each of four layouts. The narrow split also wraps Current within the word. Long code runs off the visible width of the code area. The static render does not test horizontal scrolling. I saw no other clear overlap in these pictures. The broken MDX example showed the line and incomplete tag while retaining the text below it.

| Width and appearance | First five | Last five |
|---|---|---|
| 380 pt, light, 100% | [Pages 1 to 5](night-review/sheet-0-0.png) | [Pages 6 to 10](night-review/sheet-0-5.png) |
| 1,180 pt, dark, 100% | [Pages 11 to 15](night-review/sheet-1-0.png) | [Pages 16 to 20](night-review/sheet-1-5.png) |
| 470 pt, light high contrast, 160% | [Pages 21 to 25](night-review/sheet-2-0.png) | [Pages 26 to 30](night-review/sheet-2-5.png) |
| 870 pt, dark high contrast, 130% | [Pages 31 to 35](night-review/sheet-3-0.png) | [Pages 36 to 40](night-review/sheet-3-5.png) |

## Editing and navigation

Three seeded sessions each made 300 edits. Each started in a different editor and switched every 17 steps. The driver compared the complete source after each edit, mode switch, undo and redo. All three ended at the exact original text. The model initially treated line breaks as literal paste bytes, then chose the most frequent ending after each edit. Both assumptions produced mismatches. The documented paste rule uses the ending determined when opening the file. With that rule the checks passed, and I compared the private clipboard bytes independently before paste.

The same driver checked 40 selections in each editor, 19 simultaneous selections in Source and split, mixed line endings, no final newline, tabs, combining marks, joined emoji and right-to-left text. I checked task changes, list continuation, table navigation, inline formatting, a Vim deletion and undo, a 100,000-character line and a 5,000,000-byte note. I also checked forward and backward deletion of joined emoji, flags, combining marks and a Devanagari cluster. The temporary build called the text client's marked-text callback to update, cancel and commit Japanese text in all three modes. This did not use a physical input method.

The first versions of both window scripts tried a headless-only selection step. I replaced it with native Select All or the opening caret. `night_fields.py` then passed in all three editors with Command+Option+F, replace all, undo and redo on mixed Unicode text. I checked Read search, repeated matches, folded sections, heading jumps, local links, task navigation, malformed MDX fallback and repair. No generated document ran code.

## Repeat the checks

I used the Apple M4 Pro on December 27. The queue ran one job of mine at a time. Each test used generated notes and a temporary profile. The figures below are run counts and one-minute load averages at the start of each job. I did not measure performance.

| Run | Load | Result |
|---|---|---|
| Original release build | 10.69 | One build with the product code from `530a60d3` |
| First headless checks | 29.10 | One set of 40 renders, the original Cut failure and the unmodified proof controls |
| Rebuilt editor | 10.53 | One build with the guard, the first panel checks and the marked-text callback |
| Repeated mutations | 9.85 | One full run with byte-preserving instrumentation, the 221 panel checks and the two native proofs |
| Final checks | 15.21 | One full editor replay, native app tests, repeated fault checks and controls with mutations off |

The root workspace omits the app. A name filter there passed 35 tests, so I ran the app's own test files through its isolated workspace. All 100 native tests passed, including the new replacement test at 127, 128 and 129 matches. Both large text fixtures also passed on the original build. I reran the original failed Cut and checked the exact result `ab`, the unchanged clipboard and Undo in all three modes. The shortest palette proof failed all nine cases on the rebuilt editor.

Run these commands from `blood` inside the project queue. The mutation script prints a row, the proof, the disabled operation, whether the path ran, and the exit code. An exit code of 1 on a reached mutation means the named proof rejected that build. The panel, shortcut and bullet proofs are expected to fail on this branch.

```sh
mkdir -p build/night
app/alone build app.main --release -o "$PWD/build/night/editor"
APP="$PWD/build/night/editor"
app/alone test --engine native app/*_tests.blood
python3 -B app/proof/night_mutations.py
python3 -B app/proof/night_edits.py "$APP" "$PWD/build/night/mutant"
python3 -B app/proof/night_pages.py "$APP" build/night/pages
python3 -B app/proof/fault_cut.py "$APP"
python3 -B app/proof/fault_panel.py "$APP"
python3 -B app/proof/fault_panel_matrix.py "$APP"
python3 -B app/proof/fault_split_bullets.py "$APP"
tools/proofs "$APP" night_fields.py fault_shortcut.py
```

For navigation and search I also ran the existing `nav_read.py`, `nav_controls.py`, `find_read.py`, `find_highlights.py`, `find_board.py`, `daily_navigation.py`, `daily_local_links.py`, `source_keys.py`, `selection_keys.py`, `side_keys.py`, `daily_vim_search.py`, `daily_mdx.py` and `daily_mdx_repair.py` against the fresh executable. The application change is confined to `app/typing.blood`. No native product lines changed.

## How much the checklist proves

I read 200 of the 1,014 rows marked works at `530a60d3`. I moved 32 to partly, or 16% of the sample. Five sampled rows touch excluded work. Leaving those out gives 32 of 195, or 16.4%. A weak proof means a regression could pass. It does not establish a product failure.

The remaining 814 include 26 in the three excluded groups. The sample says nothing about those 26. Applying each group's fraction marked partly to its remaining rows gives roughly 123 of the other 788. Treat that as an estimate. Several rows share the same proof and some groups contributed only two rows.

I checked the named assertion against each promise. For example, typing in a picker does not tell us which option a screen reader announces. I followed references in the reader and editor tables. A test elsewhere may cover a gap in the named proof. The mutations below cover a subset. I did not rerun every proof in the sample.

### Reproduce the sample

Use Python 3.9 and the original checklist in file order. Keep works rows with an ID, skipping SAVE, WATCH and LOCK. Give each of the 22 groups one place and divide the remaining 178 in proportion to group size. Round down, then assign spare places by largest remainder, breaking ties in file order. Visit groups alphabetically, taking each group's quota with one shared `random.Random(20261227).sample`.

### Mutation checks

I ran the cited headless proofs on a fresh build and tried 48 changes separately in a throwaway copy. All 25 proof scripts or formatting groups passed both on the original build and on the instrumented copy with the changes turned off. I chose checks that could run without a window, so this subset does not estimate the overall rate. A marker recorded each time the app actually took the changed path. All 44 reached changes made their proofs fail. Four proofs passed without ever reaching the change. The three heading and body tests use menu numbers, and the code fence test uses Undo instead of toggling the command again.

Of the 44 failures, three tested only a related part of the claim. CLIP-21 pasted into document text, TAB-15 resized the sidebar, and READ-104 clicked a photo. That leaves 41 direct checks. Catching one omission can still miss other regressions in the same row.

The first instrumented build rejected a signed integer comparison in the test hook. I corrected that comparison. I discarded the first mutation run because Python normalized a literal carriage return in the driver. The repeated run preserves the source bytes and uses the original fixtures and assertions. For the long formatting groups, the runner stops at the first failed exercise.

### Row review

The last column records the assertion I found or what it missed. A match here reflects a reading of the proof.

| Row | Proof in blood | Verdict | Check | Mutation and result |
|---|---|---|---|---|
| A11Y-20 | `daily_context_paths.py` | Match | Blocks invalid context targets and allows a sibling. |  |
| A11Y-21 | `daily_context_paths.py` | Match | Repeats the sibling check through the alias. |  |
| A11Y-15 | `daily_palette.py`, `daily_shortcuts.py` | Match | Inspects the first frame and focus before the driver settles. | Drop Open Quickly. Proof failed. |
| A11Y-02 | `reader_access.py` | Partly | The tree check finds the tab filter. It never checks the selected option or a change of selection. |  |
| APP-14 | `native_controls.py` | Excluded | The native proof sends Command+Q and asserts quit. |  |
| APP-30 | `native_controls.py` | Match | Clicks Open with a private panel and sees First. |  |
| CFG-51 | `daily_sidebar.py` | Match | Checks 180, changed widths, clamping and restart. |  |
| CFG-18 | `app/config_tests.blood`, `type_roles.py` | Match | Compares 17 pt with 20 pt and checks Menlo in both source layouts. |  |
| CFG-148 | `daily_config.py` | Match | Checks the count, line, first message and suppression on repeat. |  |
| CFG-32 | `preferences.py` | Match | Checks 58, 48, 100 and a custom 82 on restart. |  |
| CFG-143 | `pkg/page/theme_tests.blood` | Match | Checks all six scale factors, H6 ink and quote bits. |  |
| CFG-39 | `app/config_tests.blood`, `type_roles.py` | Match | Checks default 58 and a 44 character Live column. |  |
| CFG-56 | `preferences.py`, `config-files.py` | Excluded | The named checks exercise the autosave default and the disabled setting. |  |
| CFG-36 | `app/config_tests.blood`, `type_roles.py` | Match | Checks the default face index and Georgia in Live. |  |
| CFG-15 | `settings.py` | Match | Checks all open panes immediately after changing preferences. |  |
| CFG-114 | `daily_zoom.py` | Match | Checks each step, both limits and reset. | Ignore Zoom In. Proof failed. |
| CFG-34 | `app/outline_tests.blood`, `outline_levels.py` | Match | Checks default 3, explicit depth and which heading receives a rail click. |  |
| CFG-109 | `themes.py`, `app/config_tests.blood` | Match | Checks generated palettes against tokens and parses all paired names. |  |
| CFG-43 | `app/config_tests.blood`, `type_roles.py` | Match | Checks default 14 and a separate 16 pt code face. |  |
| CFG-55 | `app/outline_tests.blood`, `outline_levels.py` | Partly | The test checks the motion setting and Reduce Motion decision. It never observes a window control move. |  |
| CFG-33 | `app/outline_tests.blood`, `outline_levels.py` | Match | Checks enabled by default and verifies clicks with the rail off. |  |
| CFG-95 | `settings.py`, `preferences.py` | Excluded | The restart check does not force a pending write at quit. |  |
| CFG-83 | `watch_profile.py` | Excluded | The cited proof exercises directory watch recovery. |  |
| CFG-53 | `preferences.py` | Partly | The proof switches folder files off. It never checks the sibling list before changing the default. |  |
| CFG-141 | `pkg/page/theme_tests.blood` | Match | Checks cell size, tabular figures, leading, both insets and quote italics. |  |
| CFG-17 | `preferences.py` | Partly | It restores the chosen typography on leaving GitHub style. It never tries a disabled control. |  |
| CFG-37 | `app/config_tests.blood`, `type_roles.py` | Match | Checks both sizes, the 85 percent ratio and Source row pitch. |  |
| CLI-77 | `cli.py` | Match | Checks 32768 UTF-16 units with supplementary characters and rejects one more. |  |
| CLI-13 | `cli.py` | Partly | The mode-place step prints a position for every editor. It never distinguishes Source from Live or split. |  |
| CLI-35 | `daily_streams.py` | Match | Checks visible text before EOF, split UTF-8 and refusal to edit. |  |
| CLI-23 | `cli.py` | Partly | Invalid UTF-8 and 10 MiB plus one fail. The largest successful input is tiny, so a smaller cap would pass. |  |
| CLI-91 | `cli.py` | Match | Checks a repeated slug lands below the top and a missing one fails. |  |
| CLI-37 | `daily_streams.py` | Partly | Overflow checks the displayed byte count and exit code. It never compares the retained prefix. |  |
| CLI-38 | `daily_streams.py` | Partly | The 32 KiB assertion runs on nine bytes. The large input checks the total only. |  |
| CLI-11 | `cli.py` | Match | Rejects a NUL fixture with the binary diagnostic. |  |
| CLI-05 | `cli.py` | Match | Requires status 1 on read errors and distinguishes usage errors. |  |
| CLI-44 | `cli_export.py` | Match | Checks HTML signature, heading and literal input path. |  |
| CLI-45 | `cli_export.py` | Match | Checks PDF magic and file creation. |  |
| CLI-07 | `cli.py` | Match | Requires stderr and empty stdout on error. |  |
| CLIP-35 | `app/copying_tests.blood` | Match | Compares the padded table with the expected cells. |  |
| CLIP-27 | `app/copying_tests.blood` | Match | Compares escaped pipes and rendered cell contents. |  |
| CLIP-38 | `daily_public_images.py` | Match | Checks the inserted link and the asset bytes under public. |  |
| CLIP-02 | `clipboard_parity.py` | Match | Checks unbalanced parentheses with and without angle brackets. | Ignore Paste. Proof failed. |
| CLIP-18 | `daily_public_images.py` | Match | Checks both public and its subfolder on paste and insert. |  |
| CLIP-21 | `clipboard_parity.py` | Partly | The proof pastes in document text. It never puts focus in a text field. | Ignore Paste as Plain Text. Proof failed. |
| CLIP-40 | `daily_assets.py` | Match | Checks destination contents after refusal. |  |
| CLIP-31 | `app/copying_tests.blood` | Match | Compares nested list text including line breaks. |  |
| CLIP-43 | `daily_assets.py` | Match | Checks for both unchanged source and absent assets. |  |
| FIND-10 | `pkg/page/READER.md` | Match | Sends Command+G after Escape and checks the index. |  |
| FIND-17 | `pkg/page/EDITOR.md` | Match | Compares both replacements and their undo in the native field. |  |
| FIND-22 | `find_read.py` | Match | Contrasts literal code spacing with collapsed prose. | Drop repeated spaces. Proof failed. |
| FIND-23 | `find_read.py` | Match | Checks focus is off after Escape and reopens the bar. | Keep Find focus on Escape. Proof failed. |
| FIND-15 | `pkg/page/EDITOR.md` | Partly | The cited window case opens Replace by menu number. It never presses Command+Option+F in an editor. |  |
| FIND-32 | `find_highlights.py` | Match | Checks pixels on both sides, active and other hits, scrolling and wraparound. | Hide the background on inactive matches. Proof failed. |
| FIND-37 | `find_board.py` | Match | Checks the previous board after a write one UTF-16 unit over the limit. | Clear the previous Find value on overflow. Proof failed. |
| FIND-31 | `daily_navigation.py` | Match | Checks Back, Forward, match movement and exact code text. | Ignore Forward. Proof failed. |
| FMT-68 | `writing_parity.py` | Match | Checks insertion before the header and moving a body row above the delimiter. | Skip insertion at the header. Proof failed. |
| FMT-13 | `writing_parity.py` | Match | Checks Enter in the final cell against a complete padded row. | Ignore Enter. Proof failed. |
| FMT-124 | `daily_paste.py` | Match | Checks a private HTML board in Read and the writable editor. |  |
| FMT-28 | `writing_parity.py` | Match | Checks a multiline task conversion and retained line endings. | Ignore Task List. Proof failed. |
| FMT-05 | `writing_parity.py` | Match | Checks the exact escaped closing bracket. | Ignore link labels with a closing bracket. Proof failed. |
| FMT-65 | `writing_parity.py` | Match | Checks a single column and a header-only table with and without a trailing newline. | Ignore Delete Column. Proof failed. |
| FMT-82 | `daily_tasks.py` | Match | Selects tasks by ordinal and checks all bytes after toggle and undo. | Ignore Toggle Task. Proof failed. |
| FMT-25 | `writing_parity.py` | Partly | The proof calls Body directly. It never sends Control+Command+0. | Remove the Body shortcut. Path untested. |
| FMT-07 | `pkg/page/EDITOR.md` | Match | Checks the new caret and unchanged bytes after Tab. | Ignore Tab. Proof failed. |
| FMT-36 | `writing_parity.py` | Match | Compares all rows and the delimiter after inserting a left column. | Ignore Add Column Left. Proof failed. |
| FMT-107 | `daily_lines.py` | Match | Checks nested numbering, continuation indentation and an isolated first item. | Ignore Numbered List. Proof failed. |
| FMT-104 | `writing_parity.py` | Match | Rechecks the original bytes, BOM and selection after one undo, redo and undo. | Ignore Undo. Proof failed. |
| FMT-34 | `writing_parity.py` | Match | Checks the position and contents of the new row above. | Ignore Add Row Above. Proof failed. |
| FMT-53 | `writing_parity.py` | Partly | The long fence case uses Undo. It never runs the block command again to remove the fence. | Ignore Code on a fenced document. Path untested. |
| FMT-50 | `writing_parity.py` | Match | Checks empty insertion and removal with CRLF and no final newline. | Ignore Bold at a caret. Proof failed. |
| FMT-21 | `writing_parity.py` | Partly | The proof calls Heading 3 directly. It never sends Control+Command+3. | Remove the Heading 3 shortcut. Path untested. |
| FMT-46 | `pkg/page/EDITOR.md` | Match | Checks formatting a quoted table with a literal pipe and a CJK character. | Ignore Format Table. Proof failed. |
| FMT-61 | `daily_commands.py` | Match | Checks apply and remove in a mixed selection across three styles. | Ignore Strikethrough. Proof failed. |
| FMT-35 | `writing_parity.py` | Match | Checks the position and contents of the new row below. | Ignore Add Row Below. Proof failed. |
| FMT-85 | `daily_tasks.py` | Match | Checks quoted, nested and parenthesized task order and the one changed marker. | Ignore Toggle Task after byte zero. Proof failed. |
| FMT-117 | `writing_parity.py` | Match | Checks separated rules at a blank line, the end and the start for each ending. | Ignore Horizontal Rule. Proof failed. |
| FMT-23 | `writing_parity.py` | Partly | The proof calls Heading 5 directly. It never sends Control+Command+5. | Remove the Heading 5 shortcut. Path untested. |
| GH-11 | `github_articles.py` | Match | Checks both extraction paths and three invalid inputs. |  |
| GH-16 | `github_writing.py` | Match | Compares the complete slug list including accents, emoji and collisions. |  |
| GH-02 | `pkg/markdown/extras_tests.blood` | Match | Checks repeated text yields suffixes 1 and 2. |  |
| GH-05 | `github.py` | Match | Compares rendered bytes with the unqualified image in both appearances. |  |
| GH-19 | `github_writing.py` | Match | Requires literal double dollars before trailing text. |  |
| GH-07 | `github.py` | Match | Checks encoded equals signs in href values. |  |
| LINK-04 | `links` | Excluded | The proof compares saved bytes after jumping. |  |
| LINK-02 | `links` | Match | Checks the exact issue list with a valid and a missing image. |  |
| LINK-14 | `daily_local_links.py` | Match | Checks references, duplicate anchors, live changes, line hints and undo. |  |
| LINK-08 | `app/links_tests.blood` | Match | Checks the UTF-16 limit and long ASCII. |  |
| LIVE-07 | `daily_clicks.py` | Match | Checks exact destinations in both directions. | Ignore clicks on note links. Proof failed. |
| LIVE-10 | `pkg/page/grid_tests.blood` | Match | Compares cell hit locations with source offsets. |  |
| LIVE-26 | `pkg/page/live_work_tests.blood` | Match | Checks the two picture addresses, table link and exactly one layout rebuild. |  |
| LIVE-30 | `pkg/page/live_tests.blood` | Match | Checks resolved URLs for bare addresses and autolinks. |  |
| LIVE-08 | `daily_images.py` | Match | Opens the loaded image on Option-click and checks the caption against an omitted click. | Ignore Option-click. Proof failed. |
| LIVE-15 | `app/live_tests.blood` | Match | Compares incremental and fresh layout through front matter changes and undo. |  |
| LIVE-29 | `pkg/page/live_tests.blood` | Match | Checks code part and literal text with indentation removed. |  |
| MDX-22 | `app/mdx_ranges_tests.blood` | Match | Checks lower and upper case MDX and a compound name ending in md. |  |
| MDX-11 | `pkg/markdown/mdx_compare` | Match | Compares checksums of range output from both builds. |  |
| MDX-30 | `mdx_writing.py` | Match | Checks the metadata value and following heading after BOM and CR. |  |
| MDX-47 | `app/mdx_ranges_tests.blood` | Partly | The test checks outer spans and ordinary Markdown. It never queries membership without the extension. |  |
| MDX-24 | `daily_mdx.py` | Match | Checks nested labels, bold children, escaped markup and expression text. |  |
| MDX-48 | `app/mdx_ranges_tests.blood` | Partly | Every edit has exactly one change. It never checks simultaneous replacements. |  |
| MDX-26 | `daily_mdx.py` | Match | Requires a single paragraph around the multiline spans. |  |
| MDX-53 | `mdx_writing.py` | Match | Checks the real task changes and the incomplete expression stays literal. |  |
| MDX-31 | `app/mdx_ranges_tests.blood` | Match | Checks BOM, line and UTF-16 round trips at an astral prefix. |  |
| MDX-25 | `app/mdx_ranges_tests.blood` | Match | Compares the complete outer source through the closing tag. |  |
| NAV-09 | `pkg/page/READER.md` | Match | Checks the second file and anchor offset after following the link. |  |
| NAV-32 | `app/picker_tests.blood` | Match | Ranks word and camel case boundaries ahead of internal matches. |  |
| NAV-51 | `daily_destinations.py` | Match | Checks empty lists, stale task, missing targets and both history ends. | Ignore Back. Proof failed. |
| NAV-46 | `pkg/page/summary_tests.blood` | Partly | The test uses parser heading offsets to slice a section. It never compares them with rendered block offsets. |  |
| NAV-07 | `nav_read.py` | Partly | The keys move in the Outline list. The proof never focuses a rail marker. |  |
| NAV-19 | `nav_read.py` | Match | Clicks the footer and checks both task choices and the destination. |  |
| NAV-39 | `pkg/page/summary_tests.blood` | Match | Checks all six heading levels, nested sections and peer boundaries. |  |
| NAV-48 | `nav_controls.py` | Partly | Pointer entry and exit are checked. Keyboard focus and retaining the label during a drag are untested. |  |
| NAV-53 | `routes.py` | Match | Uses native shortcut events and verifies the heading and history destinations. |  |
| NAV-15 | `pkg/page/READER.md` | Partly | Back returns to a file that was already at the top. Always resetting the offset to zero would pass. |  |
| NAV-50 | `nav_controls.py` | Partly | The proof checks jumps, long drags and cancellation. It never brackets the three-pixel threshold. |  |
| OPEN-07 | `daily_folder_section.py` | Match | Checks collapse, restart and expansion. |  |
| OPEN-34 | `daily_open.py` | Match | Requires the alias and target as separate choices. |  |
| OPEN-13 | `daily_open.py` | Match | Uses the palette to open a named sibling and checks its bytes. |  |
| OPEN-05 | `daily_folder_limits.py` | Match | Checks two blocked reads and elapsed time between 1.99 and 3 seconds. |  |
| OPEN-29 | `app/picker_tests.blood` | Match | Checks the order of filename and path matches in a large fixture. |  |
| OPEN-28 | `daily_open.py` | Match | Checks the last choice of a 300-item slice. |  |
| OPEN-70 | `daily_urls.py` | Match | Checks accepted and ignored URL arguments against the complete tab order. |  |
| OPEN-44 | `daily_reopen.py`, `app/picker_tests.blood` | Match | Checks ordering, legacy entries and duplicates, with the 100-path cap in picker tests. |  |
| OPEN-41 | `daily_open.py` | Match | Checks the default sibling list and the disabled list. |  |
| OPEN-69 | `daily_open.py` | Match | Checks only the two allowed Target results appear. |  |
| OUT-07 | `output_words.py` | Match | Checks the image at the limit, fallback text and later words. |  |
| OUT-52 | `finished_file.py` | Match | Checks sanitized, empty and supplementary names in staged files. |  |
| OUT-24 | `export_details.py` | Partly | The proof checks PDF metadata only. The hidden window title could be wrong. |  |
| OUT-06 | `image_budget.py` | Match | Checks the last successful count of encoded images and the next refusal. |  |
| OUT-10 | `inert_documents.py`, `html_export.py` | Match | Checks the referrer policy and exported links. |  |
| OUT-44 | `daily_pagination.py`, `pkg/page/print_tests.blood` | Partly | It checks a heading stays with the first code word. A code fixture leaves two lines on the next page. No paragraph checks both sides of the break. |  |
| PERF-07 | `pkg/page/NUMBERS.md` | Partly | The cited measurements include settled footprint. The document has no check that fails at 200 MB. |  |
| PERF-04 | `pkg/page/NUMBERS.md` | Partly | The cited trials give switch p95. The document has no check that fails at 50 ms. |  |
| READ-40 | `reader_keys.py` | Match | Checks note closure and scroll offsets after Return. | Drop Return on a note. Proof failed. |
| READ-71 | `inert_documents.py` | Match | Checks inert content, visible words, the exact link list and image set. |  |
| READ-01 | `pkg/page/READER.md` | Match | Opening the fixture must allow reader selection and the reader context menu. |  |
| READ-67 | `pkg/page/print_tests.blood` | Match | Checks both callout text and body in the laid out block. |  |
| READ-19 | `pkg/page/table_tests.blood`, `tables` | Match | Compares exact order of decimal and binary sizes. |  |
| READ-104 | `reader_keys.py` | Partly | The named proof clicks a photo only. The separate chart proof clicks a diagram. | Drop viewer clicks. Proof failed. |
| READ-46 | `pkg/page/summary_tests.blood` | Match | Checks the exact boundary in UTF-16 units and one beyond. |  |
| READ-42 | `reader_keys.py` | Match | Checks document and selected character counts. |  |
| READ-87 | `pkg/page/summary_tests.blood` | Partly | An unfinished title falls back to a heading. It never checks that the metadata block itself is absent. |  |
| READ-103 | `daily_navigation.py` | Match | Checks one of two final newlines remains, success feedback and refusal. | Ignore Copy Code. Proof failed. |
| READ-100 | `pkg/page/EDITOR.md` | Match | Double-clicks a heading and checks insertion before the marker. |  |
| READ-02 | `read_fences.py` | Partly | The proof checks colored HTML spans and alias equality. It never compares the reader with Shiki output. |  |
| READ-17 | `pkg/page/table_tests.blood`, `tables` | Match | Uses 7 and 11 percent to distinguish numeric and lexical order. |  |
| READ-25 | `daily_images.py` | Match | Checks Enter in Read and split with omitted-action controls. | Ignore Return. Proof failed. |
| READ-59 | `app/notes_tests.blood`, `reader_keys.py`, `preferences.py` | Match | Checks the menu mapping and the zoom reset. |  |
| READ-30 | `reader_keys.py` | Match | Checks a magnified picture returns to fit with zero. | Ignore zero in the viewer. Proof failed. |
| READ-03 | `pkg/page/READER.md` | Match | Checks private clipboard contents after the Copy button. |  |
| READ-41 | `reader_keys.py` | Match | Checks both full and selected word counts. |  |
| READ-11 | `pkg/page/reader_layout_tests.blood` | Match | Checks both edges of the overflowing table and isolation from other blocks. |  |
| READ-37 | `reader_keys.py` | Match | Checks two focused references and reverse navigation. | Drop Tab focus. Proof failed. |
| READ-47 | `chart` | Match | Checks the SVG namespace and viewBox prefix on the clipboard. |  |
| SEC-40 | `window_state.py` | Match | Checks bogus application state in config and independently supplied real state. |  |
| SEC-10 | `app/links_tests.blood` | Match | Checks exact collision suffixes. |  |
| SEC-54 | `launch_limits.py` | Match | Checks the diagnostic and the next ready document. |  |
| SEC-60 | `inert_documents.py` | Match | Checks the exported images and later content with a pipe present. |  |
| SEC-05 | `inert_documents.py` | Match | Rejects the is attribute in exported tags. |  |
| SIDE-07 | `side_keys.py` | Match | Checks the ratio after Home at the lower limit. | Ignore Home on the divider. Proof failed. |
| SIDE-14 | `side-editor` | Match | Checks the restored 33 percent after restart. |  |
| SIDE-08 | `daily_panes.py` | Match | Checks both styles on three independently activated previews. | Ignore the reading style change. Proof failed. |
| SPELL-02 | `pkg/session/commands_tests.blood` | Match | Checks that only the visible prose ranges are returned. |  |
| SPELL-10 | `daily_suggestions.py` | Match | Checks the replacement menu, chosen suggestion and undo. |  |
| SPELL-15 | `app/spelling_tests.blood` | Match | Checks the before and after bytes including BOM and mixed line endings. |  |
| SPELL-01 | `daily_spelling.py` | Match | Checks default native ranges in two editors and a negative control. |  |
| SRC-55 | `selection_keys.py`, `native_controls.py` | Match | Checks native shortcuts and both directions of selection history. | Ignore Undo Selection. Proof failed. |
| SRC-41 | `mode_place.py` | Match | Compares the top line and caret across repeated layout transitions. |  |
| SRC-20 | `daily_frames.py` | Match | Checks line, visible row and caret offset for three fence prefixes. |  |
| SRC-28 | `source_keys.py` | Match | Checks several marker widths and outdents to the original. |  |
| SRC-17 | `source_keys.py` | Match | Checks Enter on an empty second item and Tab in ordered lists. |  |
| SRC-37 | `daily_history.py` | Match | Checks successive undo positions after two million inserted bytes and a tab switch. |  |
| SRC-48 | `source_native.py` | Match | Commits both delimiters through the text client, checks wrapping and undo. |  |
| SRC-60 | `pkg/page/fence_languages_tests.blood` | Match | Checks alias color runs in both appearances. |  |
| SRC-23 | `daily_commands.py` | Partly | The driver settles after each action. It never holds the parser busy when the first command arrives. |  |
| SRC-15 | `source_native.py` | Match | Checks the fold count and selected match after Find Next. |  |
| SRC-30 | `source_keys.py` | Match | Checks selected items, untouched neighbors and undo. | Ignore Tab on selected text. Proof failed. |
| TAB-50 | `tab_daily.py` | Match | Checks Command+X, clipboard contents and paste back. |  |
| TAB-107 | `daily_pins.py` | Match | Checks exact fragments for eight pinned names. |  |
| TAB-47 | `tab_daily.py` | Match | Supplies the private panel choice and checks the displayed file. |  |
| TAB-109 | `routes.py` | Partly | Reopening checks the tab count. It never compares the complete order and active tab after reactivation. |  |
| TAB-45 | `tab_daily.py` | Match | Checks the previous file after Command+Shift+[. |  |
| TAB-33 | `tab_panes.py` | Match | Checks that Bottom changes only the focused pane and then the other one. |  |
| TAB-48 | `pkg/page/READER.md` | Match | Checks tab counts after Command+T. |  |
| TAB-26 | `tab_panes.py` | Match | Checks both panes and the vertical divider after stacking. | Ignore Stack. Proof failed. |
| TAB-17 | `daily_alias.py` | Match | Checks the alias and a negative control with the real name. |  |
| TAB-66 | `daily_urls.py` | Match | Checks exact tab order and the literal percent name. |  |
| TAB-94 | `daily_launch_tabs.py` | Match | Checks missing and unreadable pins with a usable launch file. |  |
| TAB-97 | `daily_launch_tabs.py` | Match | Checks persisted paths and their restored order. |  |
| TAB-15 | `daily_sidebar.py` | Partly | Escape cancels a sidebar resize in this proof. It never interrupts a tab drag. | Ignore Escape while resizing the sidebar. Proof failed. |
| TAB-99 | `tab_daily.py` | Match | Checks close with a neighbor and with only the pin. |  |
| TAB-77 | `daily_launch_tabs.py` | Match | Checks initial bytes and that pinned documents remain asleep until activated. |  |
| TAB-108 | `app/tabs_tests.blood` | Match | Checks the differing ancestor in recent captions. |  |
| TAB-118 | `tab_panes.py` | Match | Checks drags past both bounds. |  |
| TAB-22 | `pkg/page/READER.md` | Partly | The cited picker uses menu 38. It never sends Command+Shift+T. |  |
| VIM-04 | `daily_mac_keys.py`, `vim-window` | Match | Checks list continuation, indentation and table movement in Insert. | Ignore Tab in Insert. Proof failed. |
| VIM-08 | `daily_mac_keys.py`, `vim-window` | Match | Checks normal deletion and undo, blocked keys and Insert behavior. |  |
| VIM-12 | `daily_display.py` | Match | Checks logical and wrapped movement, counts and exact caret positions. | Ignore j. Proof failed. |
| VIM-05 | `daily_commands.py` | Match | Checks both the Vim mode and Zen after each Escape. | Ignore Vim Escape. Proof failed. |

## Excluded

I left SAVE-01 through SAVE-241, WATCH-01 through WATCH-100 and LOCK-01 through LOCK-17 alone. The sample also included APP-14, CFG-56, CFG-83, CFG-95 and LINK-04. These checks depend on quitting, autosave, watching settings, flushing at quit or comparing saved bytes. I left their status unchanged.
