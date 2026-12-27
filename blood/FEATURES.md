# SimpleMD 0.5.0 parity checklist

Check the Apple Silicon Mac app first. Keep every ID. The paths, command names and URL scheme below describe the old app. Use the separate Blood identifiers in `blood/AGENTS.md`. Works requires a mapped test or proof. Partly means the proof covers only part of the promise or shows a difference. Missing means a known gap or no mapped proof. The latter is an evidence gap and does not establish that the feature is absent. The map in `blood/tools/coverage.py` uses the named check in the reader and editor tables for core IDs. It does not run tests. Rows marked `later: other platform` belong to Windows or Linux. Use `not applicable: old internals` only for Electron implementation details with no separate user test. The proof column then names the promise to keep elsewhere. Exclude those rows from the parity total.

Paths start at the repository root. Each evidence cell gives implementation files first, then old tests. Some rows isolate a regression within a broader action. The counts measure checks, not independent menu items. Use generated files and disposable profiles. Use --headless-render for pictures.

## Core list

### Reader

- TAB-47 Open a file, OPEN-72 open several, OPEN-64 drop files, APP-31 reopen recent notes
- READ-01 Start in Read, READ-63 show the document title, READ-51 collapse metadata
- GH-01 Alerts, GH-03 task lists, GH-04 disclosures, MDX-01 inert components
- READ-02 Highlight code, READ-102 wrap a block, READ-03 copy code
- READ-04 Inline math, READ-05 display math, READ-06 diagrams, READ-25 image viewer
- READ-11 Scroll tables, READ-13 sort columns, READ-22 copy TSV
- FIND-01 Find text, FIND-02 match case, FIND-03 use patterns, FIND-10 repeat a search
- NAV-01 Outline, NAV-06 jump to headings, NAV-19 tasks, READ-41 word count
- NAV-09 Follow local links, NAV-15 go back, NAV-16 go forward, NAV-52 copy a section
- TAB-48 New tab, TAB-41 close, TAB-22 reopen, TAB-46 pin, TAB-25 split panes
- TAB-31 Command palette, OPEN-14 Open Quickly, OPEN-01 sibling files, TAB-42 Zen
- CFG-122 Follow system colors, CFG-118 resize text, CFG-16 GitHub style, READ-57 zoom
- WATCH-01 Mark external edits, WATCH-03 mark seen, WATCH-06 follow changes, LOCK-01 review lock
- OUT-11 Print, OUT-12 PDF, OUT-01 HTML, QL-04 Finder preview

### Editor

- TAB-40 New document, READ-55 Read or Edit, READ-100 edit a block by double-click
- READ-60 Live Preview, READ-61 Side by side, READ-62 Source, SIDE-01 scroll preview
- SRC-08 Go to line, SRC-09 fold sections, SRC-24 wrapping and line numbers
- SRC-04 Continue lists, SRC-06 indent, SRC-07 outdent, SRC-02 wrap selections
- FMT-14 Bold, FMT-15 italic, FMT-18 link, FMT-19 heading, FMT-30 code block
- FMT-33 Toggle tasks, FMT-47 insert table, FMT-07 move between cells, FMT-46 format table
- CLIP-01 Paste a link, CLIP-03 paste a table, CLIP-15 insert an image, CLIP-23 copy Markdown
- FIND-15 Find and Replace, FIND-17 replace all, SPELL-01 check spelling, VIM-02 modal editing
- SAVE-07 Preserve BOM, SAVE-08 keep line endings, SAVE-56 undo without byte changes
- SAVE-14 Autosave, SAVE-240 save and Save As, SAVE-31 duplicate, SAVE-32 move
- SAVE-41 Recover drafts, SAVE-228 retry a save, SAVE-232 resolve conflicts, LINK-01 check links

## Baseline

The baseline includes `README.md`, `app/README.md`, `ROADMAP.md`, `docs/PLAN.md`, `docs/cli.md`, `docs/config.example`, `docs/config.md`, `docs/release.md`, `docs/reports/gpu-memory.md`, `docs/reports/m1-security-benchmarks.json`, `docs/reports/m1-security.md`, `docs/reports/m3-memory-tray.json`, `docs/reports/m3-memory-tray.md`, `docs/reports/m5-window-chrome.md`, `docs/reports/m6-cold-launch-verification.md`, `docs/reports/m6-workflow-verification.md`, `docs/specs/change-highlights.md`, `docs/specs/cli-ipc.md`, `docs/specs/perf-harness.md`, `docs/specs/quick-look.md`, `docs/specs/sanitizer.md`, `docs/specs/tab-design.md`, `docs/specs/windows-preview.md`. Release requirements and benchmark targets are not pass results.

## Where to continue

The per-ID tables include later proofs. The coverage map preserves the baseline. The grouped table below answers each previously unmapped check once. Start with rows marked missing or partly. A partial row names its tested behavior. Compare the remaining IDs with the original descriptions before writing a test. Keep the works and not wanted groups out of the backlog unless their evidence changes.

1. Use the [per-ID evidence](#save-review-lock-and-file-watching-by-id) for SAVE-01 through SAVE-40, LOCK and WATCH. Check the open rows first. Preserve the journal until the exact revision is safe or explicitly discarded.
2. Finish TAB, OPEN, WATCH and NAV. Check the active file near the end of a large folder, then pin restoration, sidebar navigation, split focus, external replacements and return to the same passage.
3. Finish CFG, FIND, LINK, SPELL and A11Y. Check changes during composition, installed fonts, keyboard focus, VoiceOver, fragment collisions, stale link results and the difference between open projects and a full machine search.
4. Use READ, GH, MDX, SRC, SIDE, LIVE, FMT and CLIP for reader and editor gaps. Start with table editing, pasted content, selection mapping and keyboard access. Recheck the separate Vim rows in the baseline.
5. Check SEC alongside every change to opening, rendering or export. Then cover CLI, OUT, QL, APP and PERF with their own fixtures. A window proof cannot establish command line behavior, signed installation or a performance target.

Run `python3 blood/app/proof/groups.py` and `python3 blood/tools/check-features.py` from the repository root after changing the table.

## Groups for the 1,510 checks without a previous proof

Each number uses the prefix in its row. Ranges include both ends. The full checks follow below. Use `blood/tools/coverage.py` with --baseline-ids to list the original group members. The --write option restores baseline evidence and overwrites later per-ID results.

A working group has evidence for every check. A partial group names what the proof covers. Count its other promises as open. Missing means there is no mapped proof here. The counts below include all the checks in each group, including those still open.

| Result | Groups | Old checks |
| --- | ---: | ---: |
| works | 103 | 294 |
| partly | 110 | 848 |
| missing | 59 | 341 |
| not wanted | 7 | 27 |

| Feature | Old checks | Count | Result | Evidence or reason |
| --- | --- | ---: | --- | --- |
| Copy diagram and formula source | READ 7-8, 47-48 | 4 | missing |  |
| Missing and local images | READ 9-10, 54, 75-76, 78, 118, 121 | 8 | partly | `blood/app/proof/hostile.py` checks blocked inputs. |
| Network images | READ 77 | 1 | not wanted | The reader never fetches a document resource. |
| Sort values and put blank cells last | READ 16-21 | 6 | works | `blood/pkg/page/table_tests.blood` runs "table sorts text, percentages, durations and byte sizes with blanks last" in both directions, including thousands, mixed case and numbered labels. |
| Sort and scroll tables | READ 12, 14-15 | 3 | works | `blood/pkg/page/table_tests.blood` checks "table header follows a jump across slices and gives links priority" and "table with one body row offers no sort hit or column command". |
| Copy complex cells as TSV | READ 23-24 | 2 | works | `blood/pkg/page/table_tests.blood` checks "table TSV flattens breaks and fills spans within each row group". |
| Cycle and zoom images | READ 27-30 | 4 | works | `blood/app/proof/reader_keys.py` and `blood/app/proof/viewer` check both directions, actual size, all nine zoom steps and reset to fit. |
| Linked pictures and focus | READ 26, 31 | 2 | works | `blood/app/proof/reader_keys.py` checks that Option+Enter opens the picture and Enter jumps to its local heading. Escape restores reader key handling at the original scroll offset. |
| Other viewer controls | READ 104, 106, 117 | 3 | partly | `blood/app/proof/reader_keys.py` checks the scroll position and keyboard routing after Escape. `blood/app/proof/viewer` covers two modes. |
| Inspect a diagram | READ 32-35 | 4 | missing |  |
| Preview and follow footnotes | READ 36-40 | 5 | works | "footnote hover waits 100 ms and leaves 180 ms to reach the popup" in `blood/app/notes_tests.blood` checks both deadlines. `blood/app/proof/reader_keys.py` checks Tab, Shift+Tab, Escape and Enter. |
| More footnote interactions | READ 82, 90, 116 | 3 | partly | `blood/pkg/page/select_tests.blood` checks return links to repeated mentions. |
| Estimate reading time | READ 50 | 1 | works | `blood/app/picker_tests.blood` runs "picker reports at least one minute and rounds up at 230 words". |
| Count characters and selections | READ 42, 44, 46 | 3 | works | The "reader statistics" cases in `blood/pkg/page/summary_tests.blood` check Unicode, markup, separate counts and the two million unit limit. `blood/app/proof/reader_keys.py` checks both footer labels. |
| Wait for idle | READ 43 | 1 | works | "reader counts restart after 350 ms idle" in `blood/app/notes_tests.blood` checks the deadline and a second edit. |
| Other prose counts | READ 92-98, 105 | 8 | partly | `blood/pkg/page/summary_tests.blood` checks visible prose. |
| Require a closing metadata fence | READ 87 | 1 | works | `blood/pkg/markdown/extras_tests.blood` checks a closed block and an unfinished one. |
| Expand metadata | READ 52-53, 86, 88-89, 91 | 6 | partly | `blood/pkg/markdown/extras_tests.blood` checks the metadata parser. Clicks remain open. |
| Read shortcut | READ 56 | 1 | works | "reader shortcuts separate Read, Actual Size and Zoom Out" in `blood/app/notes_tests.blood` checks the modifiers. `blood/app/proof/reader_keys.py` switches to Read twice. |
| Protected click targets | READ 101 | 1 | partly | "reader double click starts only in prose" in `blood/pkg/page/select_tests.blood` checks links and code. `blood/app/proof/reader_keys.py` checks a read-only file. |
| Toggle the first selected task | READ 119 | 1 | works | "reader task selection excludes parents" in `blood/pkg/page/summary_tests.blood` checks nested lists. `blood/app/proof/reader_keys.py` checks successive toggles in Read against exact source bytes. |
| Zoom shortcuts | READ 58-59 | 2 | works | `blood/app/proof/preferences.py` invokes Zoom Out and Actual Size. The "reader shortcuts" test in `blood/app/notes_tests.blood` checks the modifiers. |
| Derive a safe title | READ 64-65 | 2 | partly | `blood/pkg/page/summary_tests.blood` checks title precedence. |
| Render a labeled alert | READ 67 | 1 | works | `blood/pkg/markdown/extras_tests.blood` checks the alert title and ordinary quote output. |
| Render tasks | READ 66 | 1 | partly | `blood/app/proof/controls` checks both task states. |
| Highlight and copy code | READ 68-70, 74, 85, 103, 108-114 | 13 | partly | `blood/app/proof/controls` checks fence contents. |
| Limit formula rendering | READ 73, 120 | 2 | missing |  |
| Refresh anchors and references | READ 79-81 | 3 | partly | `blood/pkg/markdown/extras_tests.blood` checks heading slugs. |
| Show reading progress | READ 115 | 1 | works | "reader progress starts past 24 points of travel and clamps at the end" in `blood/app/notes_tests.blood` checks the bar geometry and threshold. |
| Choose picture sources | GH 5-7, 12, 26 | 5 | partly | `blood/app/proof/github.py` checks both themes, first match, fallback and encoded equals. Export keeps the light result only. |
| Compare GitHub articles | GH 8-11, 32 | 5 | partly | `blood/app/proof/github_articles.py` compares pinned sources and reports semantic differences offline. No browser runs. |
| Autolinks and inline syntax | GH 14, 25, 27-28 | 4 | partly | `blood/pkg/markdown/extras_tests.blood` checks address parsing. |
| Recognize GitHub math | GH 19, 22-24, 31, 33 | 6 | partly | `blood/pkg/markdown/extras_tests.blood` checks math delimiters. |
| Disambiguate footnote targets | GH 29-30 | 2 | works | "footnote targets use each document's label" in `blood/pkg/page/select_tests.blood` checks two documents and heading collisions. `blood/app/proof/reader_keys.py` jumps to the note. |
| Preserve MDX tab views | MDX 13, 16-17 | 3 | missing |  |
| Edit prose around components | MDX 18-19, 47, 50, 52-54 | 7 | partly | `blood/pkg/markdown/mdx_tests.blood` checks inert ranges. |
| Render MDX text and math | MDX 20-21, 30-33, 39 | 7 | partly | `blood/app/proof/mdx_pages.py` checks text in exported pages. |
| Ignore active and unfinished markup | MDX 27-28, 43 | 3 | partly | `blood/app/proof/mdx_output.py` checks inert output. |
| Native Find commands | FIND 27, 40 | 2 | works | `blood/app/proof/patterns` sends Command+F, Command+G and Command+Shift+G through AppKit and checks the match index. |
| Focus and Match Case | FIND 23-24, 29 | 3 | works | `blood/app/proof/find_read.py` checks input focus while typing, Escape and the case setting after reopening. |
| Search rendered text without editing it | FIND 9, 11, 20-22, 30 | 6 | works | `blood/app/proof/find_read.py` restores a middle hit, opens a disclosure and checks spacing across emphasis and code against the original bytes. |
| Bound pattern length and count dense results | FIND 4, 7 | 2 | works | `blood/app/proof/find_read.py` accepts 512 UTF-16 units, rejects 513 and displays the exact count for 5,001 hits. |
| Bound pattern matching and report errors | FIND 5-6, 36 | 3 | partly | `blood/app/proof/patterns` rejects invalid syntax. The native timeout covers one chunk. The total budget and distinct errors remain open. |
| Find across rendered blocks | FIND 26, 31-32, 39 | 4 | partly | `blood/pkg/page/select_tests.blood` checks visible matches. |
| Replace the current match | FIND 16 | 1 | works | `blood/app/proof/actions` advances to the second match, replaces it with capture group 2 and checks undo. |
| Find field focus and match counts | FIND 13, 18-19, 33-35 | 6 | partly | `blood/app/proof/large_find.py` cancels two queries, checks counts and saves two capture replacements in 10 MiB. Field undo and dense results remain open. |
| Focus and repeat Find | FIND 25, 28, 37-38 | 4 | partly | `blood/app/proof/patterns` resumes after Escape. |
| Browse tasks in Read and Source | NAV 20-22 | 3 | works | `blood/app/proof/nav_read.py` checks hints, truncation, fence exclusion and the destination in each mode. |
| Navigate headings and plain notes | NAV 7, 10, 17, 29 | 4 | works | `blood/app/proof/nav_read.py` checks arrow and boundary keys in the keyboard outline, hidden headings and sampled blocks. |
| Sample headings and follow the current position | NAV 2-4, 18, 27-28 | 6 | works | `blood/app/outline_tests.blood` checks depth, fallback, duplicate positions and the cap. `blood/app/proof/outline_levels.py` clicks the rail. |
| Open Outline and travel by shortcut | NAV 53 | 1 | works | `blood/app/proof/routes.py` checks Command+Option+Shift+O and both history keys. |
| Browse the outline and position rail | NAV 5, 25-26, 30, 47-51, 54-56 | 12 | partly | `blood/app/proof/controls` counts outline rows. |
| Copy a heading link | NAV 8 | 1 | works | `blood/app/proof/routes.py` checks Command+Shift+C against several selected headings and a filtered result. |
| Copy and follow local destinations | NAV 11-14, 23-24, 57 | 7 | partly | `blood/app/proof/navigation` checks history across files. |
| Return to a passage after a rewrite | NAV 31, 58 | 2 | missing |  |
| Prefer word starts and compact heading matches | NAV 32-33, 37 | 3 | works | `blood/app/picker_tests.blood` compares word, camel case, substring and subsequence matches. |
| Rank outline matches | NAV 34-36, 38 | 4 | works | "outline ranks tokens" and "outline limits ranked results" in `blood/app/outline_tests.blood` check byte highlights, token order, one edit, ties and zero results. `blood/app/proof/outline_levels.py` jumps with a transposed query. |
| Select sections by heading range | NAV 39-42, 44, 46 | 6 | works | `blood/pkg/page/summary_tests.blood` checks six levels, both fence types, Setext, thematic breaks, empty sections, final headings and offsets after metadata. |
| Recognize heading levels and ranges | NAV 43, 45 | 2 | works | "outline section keeps CR and CRLF after BOM and rejects stale positions" in `blood/pkg/page/summary_tests.blood` checks exact source bytes. |
| Protect pins on ordinary close | TAB 99 | 1 | works | `blood/app/proof/tab_daily.py` checks the next file and count after Command+W, the last pin and a middle-click on an inactive pin. |
| Restore valid distinct pins | TAB 137 | 1 | works | `blood/app/proof/pin_paths.py` checks the first 100 in order after relative, duplicate and NUL entries. |
| Open editor jobs at source locations | TAB 91 | 1 | works | `blood/app/proof/cli.py` checks editor jobs and line targets. |
| Cut, paste and select all | TAB 50, 52-53 | 3 | works | `blood/app/proof/tab_daily.py` checks the private clipboard and selection offsets. |
| Reset Zen, close pins explicitly and middle-click background tabs | TAB 38, 43, 122 | 3 | works | `blood/app/proof/tab_daily.py` checks a fresh launch, the native menu, counts and the selected path. |
| Choose a Read command and target the focused pane | TAB 32-33 | 2 | works | `blood/app/proof/tab_panes.py` hides Bold, toggles a selected task and scrolls each reader independently. |
| Move between panes and adjust the split | TAB 27-30, 118, 120 | 6 | works | `blood/app/proof/tab_daily.py` sends both shortcuts. `blood/app/proof/tab_panes.py` checks arrow steps, Home, double-click and both limits. |
| Keep pins still while ordinary tabs scroll | TAB 35 | 1 | works | `blood/app/proof/tab_daily.py` checks the pin frame and hit target before and after a wheel event. |
| Top tabs, paths and sizes | TAB 1-2, 4, 36-37, 101 | 6 | works | `blood/app/proof/tab_strip.py` checks the native strip, path tooltip, maximum width, pin width, gap and selected tab after a resize and a keyboard jump. |
| Wheel scrolling | TAB 34 | 1 | partly | `blood/app/proof/tab_strip.py` scrolls the ordinary tabs with the first pin fixed. The other wheel modes need tests. |
| Duplicate names and visible endings | TAB 3, 105-106 | 3 | works | `blood/app/proof/tab_strip.py` checks two matching ancestors, the differing folder and the last seven units in the labels drawn at 740 points. |
| Recent files | TAB 108 | 1 | works | "tab recent names include the first differing ancestor" in `blood/app/tabs_tests.blood` compares three paths. |
| More tab titles and controls | TAB 5-9, 39, 63, 102-104, 107 | 11 | missing |  |
| Resize and hide the tab sidebar | TAB 10-12, 114, 116-117, 134 | 7 | missing |  |
| Reveal Zen controls | TAB 13, 131 | 2 | partly | `blood/app/proof/zen` toggles chrome. |
| Reorder tabs by dragging | TAB 14 | 1 | works | `blood/app/proof/tabs.py` drags the first tab and reads its new position through accessibility. |
| Drag tabs | TAB 15, 140 | 2 | missing |  |
| Focus the same file without changing tab order | TAB 109 | 1 | works | `blood/app/proof/routes.py` reopens Creek, checks the count and closes only tabs to its right. |
| Reuse documents on open | TAB 16-17, 66-68, 79, 90, 92 | 8 | partly | `blood/app/proof/picker` refocuses an existing file. |
| Protect pins during bulk close | TAB 19 | 1 | works | `blood/app/proof/routes.py` closes other tabs and checks the surviving pin after restart. |
| Restore and protect pins | TAB 18, 77, 93-98, 100 | 9 | partly | `blood/app/proof/review` checks pin persistence and close refusal. |
| Close other tabs or tabs to the right | TAB 20-21, 128 | 3 | works | `blood/app/proof/routes.py` invokes both native menu items and checks the resulting tab counts and paths. |
| Close and reopen tabs | TAB 65, 83, 111, 129, 132 | 5 | partly | `blood/app/proof/picker` reopens a closed file. |
| Detach a tab | TAB 24 | 1 | works | `blood/app/proof/tabs.py` detaches and merges windows and checks the active document. |
| Keep tab state during moves and reloads | TAB 23, 74-75, 84, 112, 130 | 6 | missing |  |
| Split the window | TAB 26, 110, 119, 133, 139 | 5 | partly | `blood/app/proof/split` checks focus in two panes. |
| Search commands and tabs | TAB 125-127, 138 | 4 | partly | `blood/app/proof/picker` invokes a filtered command. |
| Switch by bracket and number shortcuts | TAB 44-45, 123 | 3 | works | `blood/app/proof/tabs.py` checks both shifted brackets, the first eight tabs and the last of twelve. |
| Last active tab | TAB 113 | 1 | partly | `blood/app/proof/tab_keys.py` toggles twice in one window. Split panes and replacement need checks. |
| Tab keyboard navigation | TAB 115, 136 | 2 | partly | `blood/app/proof/tab_keys.py` checks wrapping, Home and End, Escape, Enter and Space on top tabs. "tab arrow keys wrap" in `blood/app/tabs_tests.blood` checks boundaries. The sidebar is still open. |
| Accessible tab state and close | TAB 135 | 1 | partly | `blood/app/proof/tab_strip.py` checks selection and the pin description. `blood/app/proof/tab_keys.py` requests close with Delete. Edited state and split positions need tests. |
| Keyboard layout and composition | TAB 124 | 1 | missing |  |
| Copy and quit by keyboard | TAB 49, 51 | 2 | works | `blood/app/proof/window` checks clipboard text and quit. |
| Create files and edit by keyboard | TAB 141 | 1 | partly | `blood/app/proof/editor` selects all before formatting. |
| Application and window menus | TAB 54-58, 60-62, 87-89 | 11 | missing |  |
| Open developer tools | TAB 59 | 1 | not wanted | There is no Electron renderer. |
| Bind command line batches to tabs | TAB 69-73 | 5 | missing |  |
| Reload and protect the config | CFG 13-14, 68-69, 71, 92, 95 | 7 | partly | `blood/app/proof/settings.py` checks atomic replacement. |
| Edit a linked config | CFG 70, 74 | 2 | works | `blood/app/proof/preferences.py` verifies the link and target bytes. |
| Reject oversized files and FIFOs | CFG 80-81 | 2 | works | `blood/app/proof/config-files.py` checks startup and unchanged file identity. |
| Writing and code preferences | CFG 18, 36-39, 42-45, 127 | 10 | works | "config separates writing and code metrics" in `blood/app/config_tests.blood` checks Georgia, Menlo and independent metrics. `blood/app/proof/type_roles.py` switches modes. "Source uses writing metrics" in `blood/pkg/page/source_tests.blood` checks the 1.4 width ratio and gutter. |
| Code font fallback | CFG 126 | 1 | missing |  |
| Rendered and inline code | CFG 128-129 | 2 | partly | `blood/app/config_tests.blood` checks rendered code metrics. Ligature and Live Preview glyph checks remain open. |
| Wrapped Source and horizontal scrolling | CFG 145 | 1 | partly | `blood/pkg/page/source_tests.blood` checks wrapping, the centered column, gutter and horizontal caret reveal. The number size needs a drawing check. |
| Theme spacing, color and zoom | CFG 19-20, 109-110, 114, 123, 140-144 | 11 | partly | `blood/pkg/page/theme_tests.blood` checks GitHub metrics. |
| Navigate Settings and diagnose errors | CFG 23, 65, 105-106, 132-133, 137, 139, 149-151 | 11 | partly | `blood/app/proof/settings.py` checks the line number. |
| Choose an image folder | CFG 24, 35 | 2 | missing |  |
| Change reading typography | CFG 29, 31-32 | 3 | works | `blood/app/proof/preferences.py` checks defaults, both readers and restart. |
| Set reading presets in the palette | CFG 116-117 | 2 | works | `blood/app/proof/preferences.py` checks both faces and all three widths. |
| Installed text and system fonts | CFG 87, 130 | 2 | works | `blood/app/proof/installed_fonts.py` opens the native font lists and checks exclusions, generic choices, an installed font and a missing configured family. "config retains selected font names" in `blood/app/config_tests.blood` checks all three roles. |
| Font list order and failures | CFG 131 | 1 | partly | `blood/app/proof/installed_fonts.py` checks the local catalog and system entries. Sorting and error notices still need coverage. |
| Reading options and missing font fallbacks | CFG 119, 124-125 | 3 | missing |  |
| Choose outline depth | CFG 33-34 | 2 | works | `blood/app/proof/outline_levels.py` clicks a level four marker with three configurations. `blood/app/outline_tests.blood` checks the defaults. |
| Set search scope and folder collapse | CFG 48, 54 | 2 | partly | `blood/app/proof/project-links` checks both scopes. |
| Show or hide the folder list | CFG 53 | 1 | works | `blood/app/proof/preferences.py` hides the command and restores the setting. |
| Open ordinary files in tabs or windows | CFG 49 | 1 | works | `blood/app/proof/project-links` compares native tab counts before and after the switch. |
| Choose and resize the tab sidebar | CFG 50-52, 62 | 4 | missing |  |
| Choose motion and reset Zen | CFG 55, 82 | 2 | missing |  |
| Toggle autosave | CFG 56 | 1 | works | `blood/app/proof/config-files.py` checks a default idle save and preferences.py checks it off. |
| Enable Vim | CFG 57 | 1 | missing |  |
| Fetch remote images | CFG 59, 103 | 2 | not wanted | The app stays offline. |
| Install updates automatically | CFG 60 | 1 | not wanted | No updater ships with this build. |
| Register login launch | CFG 61, 91, 93-94 | 4 | missing |  |
| Migrate settings and window state | CFG 73, 75-79, 96-102, 104, 107, 136, 146 | 17 | partly | `blood/app/config_tests.blood` checks preserved lines and new defaults. |
| Page and Finder preview defaults | CFG 86, 112 | 2 | missing |  |
| Resolve picker paths, links and math | CFG 88-90 | 3 | missing |  |
| Leave Source with Escape | SRC 51 | 1 | works | `blood/app/proof/source_keys.py` checks the selection first and Read on the second press. |
| Keep edit history and place | SRC 38-39, 41 | 3 | works | `blood/app/proof/source_keys.py` switches away after 250 insertions and a 2 MB deletion, then checks undo and redo. `blood/app/proof/mode_place.py` checks 120 switches. |
| Fold and reveal sections | SRC 13-16, 43, 47 | 6 | works | `blood/app/proof/source_keys.py` checks folds across switches. `blood/app/proof/source_native.py` reveals one of three. `blood/pkg/page/fold_tests.blood` covers quote boundaries. |
| Continue and indent list items | SRC 5, 17, 26-31 | 8 | works | `blood/app/proof/source_keys.py` checks ordered widths, children, mixed endings, selections, quote prefixes and empty items. |
| Wrap selections and toggle comments | SRC 1, 3, 18, 48 | 4 | works | `blood/app/proof/source_native.py` types each delimiter, another star, plain text and Command+/ with undo. |
| Wrap selections and match delimiters | SRC 49 | 1 | partly | `blood/pkg/session/commands_tests.blood` checks emphasis. |
| Continue and indent lists | SRC 32 | 1 | partly | `blood/pkg/session/commands_tests.blood` checks nested lists. `blood/app/proof/reader_keys.py` checks successive toggles in Read against exact source bytes. |
| Unfold the current region | SRC 12 | 1 | works | `blood/app/proof/fold` checks the fold count before and after. |
| Fold code and frontmatter | SRC 10-11, 44 | 3 | works | `blood/app/proof/writing.py` folds from the body, unfolds and compares the source. |
| Fold and reveal regions | SRC 45-46 | 2 | missing |  |
| Switch into Live widgets | SRC 19-23, 25 | 6 | partly | `blood/pkg/page/source_tests.blood` checks caret placement. |
| Multiple cursors and selection commands | SRC 35, 50, 54-55 | 4 | partly | `blood/app/proof/editor_cursors.py` checks motion, deletion, paste and undo at 1, 2 and 200 cursors. Independent selection history remains open. |
| Restore history and selections | SRC 36-37, 42 | 3 | partly | `blood/app/proof/mixed.py` checks undo and redo. `blood/app/proof/transactions.in` compares declared ranges and selections. |
| Highlight and wrap source | SRC 52, 56-60 | 6 | partly | `blood/pkg/page/source_tests.blood` checks wrapping. |
| Adjust the divider by keyboard | SIDE 6-7 | 2 | works | `blood/app/proof/side_keys.py` clicks the divider, moves both ways, clamps at 20 and 80, resets with Home and returns to the caret. |
| Scroll from preview to source | SIDE 2 | 1 | works | `blood/app/proof/writing.py` checks both directions at three widths and compares the anchor block while scrolling past a tall image and diagram. |
| Link source and preview scrolling | SIDE 10-12 | 3 | missing |  |
| Refresh split previews | SIDE 3-5, 8-9, 16 | 6 | missing |  |
| Remember and reset the divider | SIDE 13-15 | 3 | works | `blood/app/proof/writing.py` checks 20 and 80 percent limits. `blood/app/proof/side-editor` reopens at 33 percent and double clicks to restore half width. |
| Switch to plain editing for large files | LIVE 2-4, 11, 37 | 5 | missing |  |
| Open images, links and code in Live | LIVE 5-9, 34 | 6 | partly | `blood/app/proof/writing.py` checks keyboard edits in an image, formula, fence, diagram and disclosure. Clicks reach the expected line in fences and disclosure labels. Image gestures remain open. |
| Click a Live table cell | LIVE 10, 19 | 2 | works | `blood/pkg/page/grid_tests.blood` clicks both headers and a blank and a filled body cell. The row stays visible. |
| Edit live tables | LIVE 17-18, 20 | 3 | partly | `blood/app/proof/writing.py` edits a quoted table in Live Preview. References and read-only Tab need separate checks. |
| Refresh Live after edits | LIVE 14-16, 21-22, 25-26, 35, 38 | 9 | partly | `blood/pkg/page/source_tests.blood` checks a stable caret. |
| Style inline widgets and references | LIVE 24, 27-33, 36 | 9 | missing |  |
| Strikethrough and inline code | FMT 4, 16-17, 53 | 4 | works | `blood/app/proof/writing.py` toggles twice, including code with embedded backticks, and checks undo. |
| Apply or remove inline formatting | FMT 2-3, 5, 48-52, 54-61 | 16 | partly | `blood/app/proof/writing.py` checks nested formatting, separate occurrences and two toggles in mixed Markdown. Equivalence for every markup combination remains open. |
| Insert a footnote | FMT 6, 32, 93, 101 | 4 | works | `blood/app/proof/writing.py` keeps the selected phrase, skips an existing number and preserves the last newline with LF, CRLF and CR. |
| Footnote labels and checkboxes | FMT 87, 96 | 2 | missing |  |
| Navigate table cells | FMT 8-9, 11-13, 66, 73-74 | 8 | works | `blood/app/proof/writing.py` checks Tab, Shift-Tab, Enter, Shift-Enter and append in Source and Live Preview. It covers quoted and pipe-less tables. |
| Start on the delimiter | FMT 75 | 1 | works | `blood/app/proof/writing.py` checks Tab and Shift-Tab from the delimiter with all three line endings. |
| Toggle selected task markers | FMT 92 | 1 | works | `blood/app/proof/writing.py` checks only the marker bytes change with LF, CRLF and CR. |
| Toggle the intended task | FMT 10, 81-85, 88-89, 100 | 9 | partly | `blood/app/proof/writing.py` checks a real task below a fenced example. Nested quoted tasks and MDX still need checks. |
| Apply headings, body, lists, quotes and rules | FMT 20-29, 31, 90 | 12 | works | `blood/app/proof/writing.py` checks each command and undo with LF, CRLF and CR. |
| Preserve list and fence structure | FMT 91, 94-95, 102-103, 107-108, 113-114, 116-117 | 11 | partly | `blood/pkg/session/commands_tests.blood` checks list structure and fences. Setext conversion is open. |
| Add, delete, move and align table cells | FMT 34-45, 67-68 | 14 | works | `blood/app/proof/writing.py` checks every command, header promotion, moving rows across the divider and undo. |
| Preserve table boundary and column | FMT 65, 69-70, 76 | 4 | works | `blood/app/proof/writing.py` checks deletion of the last row or column, empty outer cells and typing after adding a column or deleting a row. |
| Insert a table between paragraphs | FMT 64, 115 | 2 | partly | `blood/app/proof/writing.py` checks separation from adjacent prose. Replacing selected text needs a separate check. |
| Preserve table cell bytes | FMT 62, 72, 78 | 3 | works | `blood/app/proof/writing.py` checks escaped pipes, a following list, and unchanged cells with LF, CRLF and CR. |
| Keep table containers | FMT 71 | 1 | works | `blood/app/proof/writing.py` formats ragged rows under list and quote prefixes and checks undo. |
| Parse and pad Markdown tables | FMT 63, 77, 79, 119 | 4 | partly | `blood/pkg/page/grid_tests.blood` compares 2,000 rows with the parser. `blood/app/proof/writing_bytes.py` checks backticks and alignment. The reader treats a pipe following two backslashes as cell text. |
| Protect source and undo commands | FMT 97-99, 104-106, 109, 118, 120 | 9 | partly | `blood/app/proof/editor` undoes emphasis. |
| Discover writing commands | FMT 110-112, 121-124 | 7 | missing |  |
| Paste URLs over selections | CLIP 2, 42-46 | 6 | partly | `blood/app/proof/writing.py` checks an unmatched parenthesis, plain paste and undo. More protected ranges need checks. |
| Paste spreadsheet rows | CLIP 4-6 | 3 | works | `blood/app/proof/writing.py` inserts TSV with an empty cell between two words, checks CRLF and undoes. |
| Plain and fallback paste | CLIP 7, 35 | 2 | partly | `blood/app/proof/writing.py` checks plain text over a selection. |
| Copy selections in other formats | CLIP 8-11, 24-25, 47 | 7 | partly | `blood/app/proof/navigation` checks Markdown copies. |
| Insert and store images | CLIP 12-14, 16-18, 37-41, 50-51 | 13 | partly | `blood/app/proof/actions` checks a copied file and caret. |
| Clipboard context actions | CLIP 19-22, 48, 52 | 6 | missing |  |
| Convert HTML to Markdown | CLIP 26-34, 36, 49 | 11 | partly | `blood/app/copying_tests.blood` checks styles, links, lists, scripts and tables. Mixed HTML and size limits remain open. |
| Open large, protected or binary files | SAVE 2-3, 5-6, 120-121, 177-180 | 10 | partly | `blood/pkg/store/save_tests.blood` rejects oversized reads and checks permissions. `blood/pkg/session/protection_tests.blood` checks the 64 MiB edit limit including the BOM. NUL input is refused. Read counts and coarse timestamps remain untested. |
| Preserve original line endings through edits | SAVE 9-11, 57-59 | 6 | works | `blood/pkg/session/protection_tests.blood` checks paste, deletion, undo, simultaneous changes, trailing spaces and a missing final newline. `blood/pkg/text/cases_tests.blood` checks every tie. |
| First autosave thresholds | SAVE 12-13 | 2 | works | `blood/pkg/session/session_tests.blood` checks twelve characters and edits 1500 ms apart. |
| Guard the first small edit | SAVE 15, 81-82, 125-128 | 7 | partly | `blood/pkg/session/session_tests.blood` checks first edits and undo. `blood/pkg/session/protection_tests.blood` checks the five-second deadline. Immediate close and the guard after every reading action still need tests. |
| Choose a Save As destination | SAVE 17, 48, 83, 158-159, 229, 238-239 | 8 | partly | `blood/app/proof/actions` checks new destinations. `blood/app/proof/saving.py` saves a read-only copy. Folder suggestions and maximum name lengths still need panel tests. |
| Publish a complete file exclusively | SAVE 18-20, 25-26, 67, 105, 108, 110-111, 189-190 | 12 | partly | `blood/pkg/store/names_tests.blood` checks exclusive rename, hard links and refusal when neither is available. Directory sync errors still fail the save. Concurrent publication needs more than a simulated disk. |
| Preserve Finder tags, extended attributes and ACLs | SAVE 27-28 | 2 | works | `blood/pkg/store/save_tests.blood` checks three exchanges with metadata. |
| Report metadata and permission failures | SAVE 30, 162, 193-194 | 4 | partly | `blood/pkg/store/disk_tests.blood` checks the metadata warning. `blood/pkg/store/save_tests.blood` checks lost write access and a folder in place of a note. `blood/app/proof/save_races.py` verifies the status message after a simulated attribute failure. |
| Move, rename or duplicate | SAVE 33-38, 94, 96-104, 106-107, 153-154, 218, 225 | 22 | partly | `blood/pkg/store/save_tests.blood` checks case-only rename and occupied names. `blood/app/proof/actions` checks moves and duplicates. `blood/app/proof/saving.py` renames and undoes. Cross-volume moves, sharing and CLI errors remain unverified. |
| Protect and limit draft storage | SAVE 39-40, 49-51, 147, 160, 187 | 8 | partly | `blood/pkg/store/journal_tests.blood` checks private locks and corrupt records. `blood/app/proof/draft_limit.py` checks both limits and the oldest draft. |
| Resolve or merge competing edits | SAVE 43-45, 65, 77-78, 144, 156, 163-164, 205-206 | 12 | partly | `blood/app/proof/watch_save.py` checks both choices after a hidden edit. `blood/pkg/session/protection_tests.blood` rejects an outdated choice after deletion or replacement. The tests do not cover all combinations of locked conflicts and change marks. |
| Wait for operations on quit | SAVE 46-47, 174-176, 183, 241 | 7 | missing | No test freezes every window while exports, incoming opens and stdin compete with quit. |
| Copy file paths | SAVE 52-53, 93 | 3 | works | `blood/app/proof/paths.py` checks absolute and repository-relative paths and refusal outside a repository. |
| Recheck the original before a save | SAVE 54, 61-62, 64, 116, 118, 123-124, 192, 214-215 | 11 | partly | `blood/pkg/store/save_tests.blood` checks deletion, retargeted links, multiple hard links and revoked permissions. |
| Isolate tabs and stale replies | SAVE 68-69, 72-75, 79-80, 89-92 | 12 | partly | `blood/app/proof/mixed.py` checks three documents. No test covers the Git or stdin cases. |
| Save during typing or a stalled write | SAVE 84-86, 136-143, 148, 216-217, 221, 226-227 | 17 | partly | `blood/pkg/session/protection_tests.blood` checks retry intervals and a failed Save As. `blood/pkg/session/actions_tests.blood` checks late replies. `blood/app/proof/stalled_save.py` stops a staged save. A kernel call in progress must return first. |
| Recover after interruption | SAVE 87, 181-182, 184-186, 219-220 | 8 | partly | `blood/app/proof/recovered.py` kills the editor again during recovery and checks same-named notes and damaged logs. `blood/pkg/session/protection_tests.blood` checks the new recovery path. The editor recovers automatically. The tests do not force a crash during every cleanup step. |
| Compare against Git | SAVE 88 | 1 | missing | The editor has no Git HEAD watcher. |
| Confirm changes at close | SAVE 129-130, 145-146, 149-152, 155, 157, 222-224 | 13 | partly | `blood/app/proof/saving.py` checks failed saves at close and quit, recovery and cancel. `blood/app/proof/preferences.py` checks quit choices. `blood/app/proof/quit_saves.py` checks two same-named windows and permission loss. Discard during input remains untested. |
| Recover from a failed replacement | SAVE 161, 195-204 | 11 | partly | `blood/pkg/store/disk_tests.blood` injects disk-full errors during write, flush and close and checks a successful retry. The tests do not cover every rollback race or helper failure. |
| Detect missing files and offer recreation | SAVE 165-173, 230-231, 236-237 | 13 | partly | `blood/app/proof/watch_save.py` checks recreation without losing the moved file, a folder blocking a save and permission loss. Cross-device errors and loss of access during publication still need tests. |
| Compare two versions | SAVE 233-235 | 3 | partly | `blood/app/proof/saving.py` checks the difference count and narrow view. `blood/app/saving_tests.blood` checks Unicode and line endings. Scroll synchronization, navigation and high contrast still need interaction tests. |
| Mark changes seen and jump between them | WATCH 4-5, 80-82, 90-93 | 9 | partly | `blood/app/proof/review` checks two changes. |
| Follow the end of a file | WATCH 7-8, 73, 83, 95 | 5 | partly | `blood/app/proof/follow_save.py` checks scrolling away, returning, jumping to the end and stopping. `blood/app/proof/writer.py` checks updates. |
| Bound fine change highlights | WATCH 9-15, 33, 96-97 | 10 | missing |  |
| Inspect and restore deletions | WATCH 16-18, 94 | 4 | missing |  |
| Compare with Git HEAD | WATCH 19-23, 48-58, 62, 100 | 18 | missing |  |
| Watch replacements and hidden documents | WATCH 24, 60-61, 63-72, 75-79, 98-99 | 20 | partly | `blood/app/proof/watch_save.py` changes an inactive note while autosave is enabled. `blood/app/proof/writer.py` checks repeated replacements. |
| Match rewritten paragraphs | WATCH 25-32, 34-35, 38-47 | 20 | partly | `blood/pkg/page/change_tests.blood` checks insertion and deletion. |
| Update after a rename or conflict | WATCH 37, 84-89 | 7 | partly | `blood/app/proof/returned.py` checks that restoring the original clears a hidden conflict and keeps local edits. `blood/app/proof/rename_watch.py` checks external renames, moves and backup names. |
| Read and unlock a protected note | LOCK 8, 10, 13, 15, 17 | 5 | works | `blood/app/proof/review_keys.py`, `blood/app/proof/locked.py` and `blood/app/proof/follow_save.py` check palette actions, relayed opens, menu state, close and footer unlock. |
| Unlock from the menu | LOCK 9 | 1 | works | `blood/app/proof/config-files.py` toggles the lock twice before editing. |
| Lock and unlock review | LOCK 5-7, 11, 14 | 5 | partly | `blood/app/proof/paths.py` checks blocked commands. `blood/app/proof/follow_save.py` unlocks from the footer. The tests do not cover CLI jumps, folding or every macOS service. |
| Recover or relay a locked document | LOCK 12, 16 | 2 | partly | `blood/app/proof/paths.py` checks that opening a locked note again preserves its lock. `blood/app/proof/saving.py` saves a copy and recreates a missing locked note. `blood/app/proof/locked.py` checks input refusal. Pending image warnings still need tests. |
| Enable neighboring files by default | OPEN 41 | 1 | works | `blood/app/proof/config-files.py` checks the default and preferences.py checks disabling. |
| List visible Markdown files and track changes | OPEN 33-34, 40 | 3 | works | `blood/app/proof/picker` checks Finder order and exclusions. `blood/app/proof/folders.py` checks a named link, removal, addition and a hidden file. |
| Center the file list on the current document | OPEN 3 | 1 | works | `blood/app/proof/folders.py` compares all 300 names at the end of a folder with 10,000 files. |
| Handle large and missing folders | OPEN 35 | 1 | partly | `blood/app/proof/folders.py` finds the last of 10,000 files. A deleted folder remains untested. |
| List neighboring files | OPEN 2, 4-8, 27, 37-39, 42-43, 74, 79 | 14 | partly | `blood/app/proof/picker` checks file order and filtering. |
| Navigate with pins, history and wraparound | OPEN 10, 12, 36 | 3 | works | `blood/app/proof/routes.py` keeps the pin and returns through Back. `blood/app/proof/folders.py` wraps both ways and starts from an unlisted text file. |
| Navigate neighboring files | OPEN 9, 11, 13, 32, 68 | 5 | partly | `blood/app/proof/routes.py` switches in place from Read. Edited tabs stay open. |
| Refresh the index on reopening | OPEN 63 | 1 | works | `blood/app/proof/folders.py` adds a match between two searches. |
| Manage recent files | OPEN 15, 44-47, 65-66, 75-77 | 10 | missing |  |
| Walk the project on demand | OPEN 16-19, 50-51, 58 | 7 | partly | `blood/app/proof/nearby` checks a depth boundary. |
| Skip hidden folders, dependencies and app bundles | OPEN 69 | 1 | works | `blood/app/proof/nearby` excludes all three. |
| Rank the full candidate list before limiting results | OPEN 20, 29-31, 56, 59 | 6 | works | `blood/app/picker_tests.blood` checks 100,000 paths, a late best match, filename priority, open and recent order and subsequences. |
| Rank files in Open Quickly | OPEN 48, 60, 67 | 3 | missing |  |
| Search outside this project | OPEN 21-22, 52-53, 57, 78 | 6 | partly | `blood/app/proof/project-links` checks open folders only. |
| Focus an existing tab | OPEN 25 | 1 | works | `blood/app/proof/picker` selects an open file by fuzzy name. |
| Open Quickly keeps results in tabs | OPEN 23 | 1 | works | `blood/app/proof/project-links` checks the new tab even in window mode. |
| Open Quickly by keyboard and open beside the current file | OPEN 24, 61, 73 | 3 | works | `blood/app/proof/routes.py` sends Command+Shift+O and Command+Return, keeps the first document and checks the split. `blood/app/proof/picker` focuses an existing tab. |
| Open a search result in a chosen pane | OPEN 26, 28, 55, 71 | 4 | missing |  |
| Accept file URLs | OPEN 70 | 1 | missing |  |
| Bound link checking | LINK 6, 9-11 | 4 | works | `blood/app/proof/link_limits.py` checks input size and the fragment file cap. `blood/app/links_tests.blood` checks both deadlines. |
| Resolve static Astro pages and collections | LINK 13 | 1 | works | `blood/app/proof/project-links` checks two source trees and fragments. |
| Explain ambiguous or incomplete checks | LINK 17-18 | 2 | partly | `blood/app/proof/link_limits.py` checks document order, disabled stdin, complete and incomplete results. Worker failure has no end-to-end proof. |
| Print help, version and errors | CLI 1-8, 90, 130, 135, 145-146 | 13 | partly | `blood/app/proof/cli.py` checks status codes and the first failed target. Follow and waiters remain open. |
| Open paths and batches | CLI 9-18, 77, 112, 132-134 | 15 | partly | `blood/app/proof/cli.py` checks literal names, batch order and missing parents. Missing files do not create drafts. |
| Navigate to a line or fragment | CLI 19-22, 78-79, 91 | 7 | partly | `blood/app/proof/cli.py` checks line and slug limits. Application URLs remain open. |
| Read standard input | CLI 23-26, 80, 131, 148 | 7 | partly | `blood/app/proof/cli.py` checks read-only Markdown and MDX. Saving remains open. |
| Wait for a document to close | CLI 27-33, 100, 102, 120 | 10 | missing |  |
| Follow a stream | CLI 34-43, 85-88, 114-115, 121 | 17 | missing |  |
| Export without a window | CLI 44-50, 129 | 8 | works | `blood/app/proof/cli_export.py` checks HTML, PDF and PNG output, literal names, mode bits, hard links, symlinks and FIFOs. |
| Authenticate local clients | CLI 51-55, 57-62, 74, 81, 97, 99, 101, 104-109, 111, 113 | 24 | missing |  |
| Open application URLs | CLI 63-66, 82-83, 98, 136-138 | 10 | missing |  |
| Install the command line tools and launchers | CLI 67-70, 89, 139-141, 144 | 9 | missing |  |
| Start and drain the command server | CLI 92-93, 95-96, 116, 118-119, 123, 143, 147 | 10 | missing |  |
| Export a self-contained HTML file | OUT 2-10, 23, 25, 31-35, 37-40, 54 | 21 | partly | `blood/app/proof/html_export.py` checks embedded content. |
| Print and paginate | OUT 13-14, 24, 30, 43-46, 49-51, 55-56 | 13 | partly | `blood/app/proof/output` extracts PDF text. |
| Drag an export | OUT 15-22, 52 | 9 | missing |  |
| Choose an export destination | OUT 26-29, 47-48, 53, 57 | 8 | partly | `blood/app/proof/output` refuses an occupied PDF. |
| Show a bounded Finder preview | QL 1-3, 5-8, 18-24, 26-28 | 17 | partly | `blood/app/proof/preview` calls the provider directly. |
| Embed Finder images | QL 9-13 | 5 | missing |  |
| Draw Finder thumbnails | QL 14-16, 29-31 | 6 | missing |  |
| Decide what to spellcheck | SPELL 3, 6, 16, 19 | 4 | partly | `blood/pkg/session/commands_tests.blood` checks prose exclusions. |
| Undo a correction separately | SPELL 9 | 1 | works | `blood/app/proof/corrections` supplies a correction on a private board and undoes it separately from the space. Fenced code stays untouched. |
| Validate corrections | SPELL 7-8, 15, 20 | 4 | missing |  |
| Show spelling suggestions and add words | SPELL 10-12, 14 | 4 | missing |  |
| Check, stage and install updates | APP 1-7, 46-53, 55-56, 68-70 | 20 | not wanted | No updater ships with this build. |
| Offer to become the default editor | APP 8, 33-35, 38-39, 74, 77-78 | 9 | missing |  |
| Launch at login and stay resident | APP 10-12, 27, 40, 71 | 6 | missing |  |
| Application and status menus | APP 13-14, 21-26, 28-30, 32, 60-62, 72, 81 | 17 | partly | `blood/app/proof/window` checks opening and quitting. |
| Limit the recent menu and clear search history | APP 15-16 | 2 | works | `blood/app/proof/routes.py` starts with fifteen entries, checks the menu limit and checks Open Quickly after clearing. |
| Manage individual recent paths | APP 42, 45, 59 | 3 | partly | `blood/app/proof/window` checks recent files. |
| Save and locate settings | APP 17-20 | 4 | missing |  |
| Welcome, About and notices | APP 58, 66-67, 73, 75-76 | 6 | missing |  |
| Register document types and previews | APP 63-65, 79 | 4 | missing |  |
| Reload a crashed renderer | APP 80 | 1 | not wanted | No Electron renderer runs. |
| Expose the selected picker option | A11Y 2 | 1 | works | `blood/app/proof/routes.py` moves to Brook and reads its row through the native accessibility tree. |
| Read task, table and navigation states | A11Y 4, 7-10, 12-14, 22-23 | 10 | partly | `blood/app/proof/controls` checks accessibility roles and values. |
| Reduce motion | A11Y 5-6 | 2 | works | "outline depth and motion settings round trip and respect Reduce Motion" in `blood/app/outline_tests.blood` checks that either preference disables the Document Info fade. |
| Animate controls and respond to preference changes | A11Y 16-19, 27 | 5 | missing |  |
| Keyboard focus and announcements | A11Y 11, 20-21, 24-26 | 6 | partly | `blood/app/proof/picker` checks typing over an editor. |
| Restrict author markup | SEC 1-10, 45-51, 56-57 | 19 | partly | `blood/app/proof/hostile.py` checks copied text and no connection. |
| Block active and remote content | SEC 11-14, 18-22, 26, 29, 41-42, 61-64, 68 | 18 | partly | `blood/app/proof/hostile.py` listens for unexpected requests. |
| Contain local resources | SEC 15-17, 27, 30-34, 43, 52-55, 58-60, 65-67, 69 | 21 | partly | `blood/app/proof/links` checks symlinks and special files. |
| Validate command requests | SEC 23-25, 37-40, 71-72 | 9 | missing |  |
| Restrict webContents | SEC 44 | 1 | not wanted | There is no web view. |
| Harden the signed build | SEC 70 | 1 | missing |  |
| Keep editing and counting responsive | PERF 5-6, 35, 82-85, 107, 109-110 | 10 | partly | `blood/app/proof/mixed.py` compares layouts after edits. |
| Render long files progressively | PERF 11, 13-15, 19, 25-28, 40, 86, 89-91, 94, 99-100, 104, 106 | 19 | partly | `blood/app/proof/large` opens a generated note. |
| Validate benchmark samples | PERF 44, 46-50, 53-54, 56 | 9 | missing |  |
| Invalidate resource caches | PERF 58, 80 | 2 | missing |  |
| Bound MDX rendering | PERF 69-72, 102 | 5 | partly | `blood/app/proof/mdx_pages.py` checks example pages. |

## Reading and rendering

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| READ-01 | Open Markdown in Read by default. | `app/src/shared/open-policy.ts` `app/src/main/main.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Interaction test<br>Blood: `blood/pkg/page/READER.md` | works |
| READ-02 | Highlight supported code fences with Shiki. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-03 | Copy a fence without its delimiters. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Clipboard comparison<br>Blood: `blood/pkg/page/READER.md` | works |
| READ-04 | Render inline math with KaTeX. | `app/src/shared/github-math.ts` `app/src/main/markdown.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture<br>Blood: `blood/pkg/page/READER.md` | works |
| READ-05 | Render display math with KaTeX. | `app/src/shared/github-math.ts` `app/src/main/markdown.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture<br>Blood: `blood/pkg/page/READER.md` | works |
| READ-06 | Render supported Mermaid diagrams with Pele. | `app/src/renderer/diagrams.ts` `app/src/shared/render-core.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture<br>Blood: `blood/pkg/page/READER.md`, `blood/pkg/diagram/families_tests.blood`, `blood/pkg/diagram/solver_tests.blood` | partly |
| READ-07 | Offer Copy Source when math fails. | `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Clipboard comparison<br>Blood: `blood/pkg/page/chart_tests.blood` checks the two Copy targets and their original text after failed layout. | works |
| READ-08 | Offer Copy Source when diagrams fail. | `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Clipboard comparison<br>Blood: `blood/pkg/page/chart_tests.blood` checks the two Copy targets and their original text after failed layout. | works |
| READ-09 | Show alt text for missing images. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture<br>Blood: `blood/app/proof/picture_choices.py` | works |
| READ-10 | Distinguish blocked images from missing ones. | `app/src/shared/render-core.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` `app/test/render-ux.test.ts` | Headless picture<br>Blood: `blood/app/proof/picture_choices.py` | works |
| READ-11 | Scroll wide tables within their own bounds. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/reader_layout_tests.blood` hits the metadata disclosure, checks row bounds and picture ratio and scrolls a wide table to both edges without moving the document. | works |
| READ-12 | Keep headers visible in tall tables. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-13 | Cycle sortable headers through ascending, descending and original order without editing source. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-14 | Ignore link clicks inside sortable headings. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-15 | Leave single-row tables unsorted. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-16 | Sort numbers with thousands separators numerically. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Fixture test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-17 | Sort percentages numerically. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Fixture test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-18 | Normalize durations from ns through days before sorting. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Fixture test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-19 | Compare decimal and binary byte sizes by value. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Fixture test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-20 | Use natural case-insensitive order for text. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Fixture test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-21 | Keep empty cells last in both directions. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Fixture test<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-22 | Copy TSV in the displayed order. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Clipboard comparison<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-23 | Replace embedded tabs and newlines with spaces in TSV. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Clipboard comparison<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-24 | Emit empty fields beneath or beside spanning cells. | `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Clipboard comparison<br>Blood: `blood/pkg/page/table_tests.blood` checks painted sticky headers, link hits, single rows, all sort cycles, units, ties, blanks, source bytes and TSV spans. `blood/app/proof/tables` reads the clipboard. | works |
| READ-25 | Open a loaded image at Enter in Read or the split preview. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. Split uses View Picture to leave Enter available for typing. | partly |
| READ-26 | Follow a linked image at Enter and view it at Option+Enter. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-27 | Cycle images with Left and Right. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-28 | Offer actual pixel size. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-29 | Zoom through 25, 50, 75, 100, 125, 150, 200, 300 and 400 percent. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-30 | Reset to fit with 0. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-31 | Restore focus and scroll on Escape. | `app/src/renderer/read-image-view.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-32 | Open a diagram in a zoomable viewer. | `app/src/renderer/read-image-view.ts` `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/chart` checks zoom, caption, dimensions and SVG clipboard output. The native viewer draws a separate picture with no shared DOM IDs. | works |
| READ-33 | Preserve the SVG viewBox while assigning unique IDs. | `app/src/renderer/read-image-view.ts` `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Fixture test<br>Blood: `blood/app/proof/chart` checks zoom, caption, dimensions and SVG clipboard output. The native viewer draws a separate picture with no shared DOM IDs. | works |
| READ-34 | Show diagram dimensions. | `app/src/renderer/read-image-view.ts` `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Headless picture<br>Blood: `blood/app/proof/chart` checks zoom, caption, dimensions and SVG clipboard output. The native viewer draws a separate picture with no shared DOM IDs. | works |
| READ-35 | Show the diagram caption. | `app/src/renderer/read-image-view.ts` `app/src/renderer/diagrams.ts` `app/src/renderer/pane.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Headless picture<br>Blood: `blood/app/proof/chart` checks zoom, caption, dimensions and SVG clipboard output. The native viewer draws a separate picture with no shared DOM IDs. | works |
| READ-36 | Show a note after 100 ms of hover intent. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Timed interaction test<br>Blood: `blood/app/notes_tests.blood` checks hover, crossing and idle deadlines and the progress bar geometry. | works |
| READ-37 | Show a note on reference focus. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-38 | Allow 180 ms to cross into the popup. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Timed interaction test<br>Blood: `blood/app/notes_tests.blood` checks hover, crossing and idle deadlines and the progress bar geometry. | works |
| READ-39 | Dismiss the note with Escape. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-40 | Activate a reference to jump to the note. | `app/src/renderer/footnote-preview.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-41 | Show prose word count in the footer. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-42 | Show prose character count. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Headless picture<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-43 | Recompute reading statistics after 350 ms of idle time. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Timed interaction test<br>Blood: `blood/app/notes_tests.blood` checks hover, crossing and idle deadlines and the progress bar geometry. | works |
| READ-44 | Count the selection separately. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-45 | Exclude frontmatter, fenced and indented code, import lines, markup and link destinations. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: `blood/pkg/page/summary_tests.blood` checks "reader statistics count visible characters" and "prose counts static HTML and MDX children" | works |
| READ-46 | Stop full prose counts above 2,000,000 characters. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: `blood/pkg/page/summary_tests.blood` checks title fallback, selection ranges, reference destinations, scalar counts and the UTF-16 limit. | works |
| READ-47 | Copy a diagram as SVG with its namespace and viewBox. | `app/src/renderer/diagrams.ts` `app/src/renderer/read-image-view.ts`<br>`app/test/reader-superpowers-dom.test.ts` | Clipboard comparison<br>Blood: `blood/app/proof/chart` checks zoom, caption, dimensions and SVG clipboard output. The native viewer draws a separate picture with no shared DOM IDs. | works |
| READ-48 | Omit diagram controls from printed output. | `app/src/renderer/diagrams.ts` `app/src/renderer/style.css`<br>`app/test/reader-superpowers-dom.test.ts` | Inspect printed PDF<br>Blood: Needs a diagram print fixture. | missing |
| READ-49 | Count inline code as prose. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: `blood/pkg/page/summary_tests.blood` | works |
| READ-50 | Round reading time up at 230 words per minute with a minimum of one minute. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: `blood/app/picker_tests.blood` checks the minimum and rounding at 230 words. | works |
| READ-51 | Collapse frontmatter initially. | `app/src/renderer/author-html.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Headless picture<br>Blood: `blood/pkg/page/READER.md` | works |
| READ-52 | Expand metadata on summary click. | `app/src/renderer/author-html.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Interaction test<br>Blood: `blood/pkg/page/reader_layout_tests.blood` hits the metadata disclosure, checks row bounds and picture ratio and scrolls a wide table to both edges without moving the document. | works |
| READ-53 | Contain wide nested values within the article. | `app/src/renderer/author-html.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Headless picture<br>Blood: `blood/pkg/page/reader_layout_tests.blood` hits the metadata disclosure, checks row bounds and picture ratio and scrolls a wide table to both edges without moving the document. | works |
| READ-54 | Preserve image aspect ratio during layout. | `app/src/renderer/author-html.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Headless picture<br>Blood: `blood/pkg/page/reader_layout_tests.blood` hits the metadata disclosure, checks row bounds and picture ratio and scrolls a wide table to both edges without moving the document. | works |
| READ-55 | Invoke Read / Edit with Command+E. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| READ-56 | Invoke Read with Command+Option+0. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Interaction test<br>Blood: `blood/app/notes_tests.blood` checks menu bindings. `blood/app/proof/reader_keys.py` and `blood/app/proof/preferences.py` verify mode and scale. | works |
| READ-57 | Invoke Zoom In with Command+=. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/READER.md` | works |
| READ-58 | Invoke Zoom Out with Command+-. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Interaction test<br>Blood: `blood/app/notes_tests.blood` checks menu bindings. `blood/app/proof/reader_keys.py` and `blood/app/proof/preferences.py` verify mode and scale. | works |
| READ-59 | Invoke Actual Size with Command+0. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Interaction test<br>Blood: `blood/app/notes_tests.blood` checks menu bindings. `blood/app/proof/reader_keys.py` and `blood/app/proof/preferences.py` verify mode and scale. | works |
| READ-60 | Invoke Live Preview with Command+Option+1. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| READ-61 | Invoke Side by side with Command+Option+2. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| READ-62 | Invoke Source with Command+Option+3. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts` `app/src/shared/commands.ts`<br>`app/test/daily-driver-dom.test.ts` | Interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| READ-63 | Use a nonempty string or numeric frontmatter title, then the first H1, filename stem or Untitled. | `app/src/shared/document-title.ts`<br>`app/test/document-title.test.ts` | Fixture test<br>Blood: `blood/pkg/page/summary_tests.blood` checks title fallback, selection ranges, reference destinations, scalar counts and the UTF-16 limit. | works |
| READ-64 | Replace unsafe title characters with underscores, remove trailing dots and spaces, use Untitled if empty and cap the export stem at 120 UTF-16 units. | `app/src/shared/document-title.ts`<br>`app/test/document-title.test.ts` | Fixture test<br>Blood: `blood/app/proof/finished_file.py` | works |
| READ-65 | A leading byte order mark does not break frontmatter. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/output_words.py` reads the exported title after a BOM. | works |
| READ-66 | Emit disabled task checkboxes until the interactive reader binds their controls. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/inert_documents.py` checks static task text. `blood/app/proof/reader_access.py` activates the native checkbox through the app. | works |
| READ-67 | Render an alert as a labeled block instead of an ordinary quote. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture<br>Blood: `blood/pkg/page/print_tests.blood` checks the native callout label and body. | works |
| READ-68 | Unknown languages fall back to plain code. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Headless picture<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-69 | Curated language aliases highlight cleanly via lazy Shiki grammars. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/markdown.test.ts` | Headless picture<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-70 | Mermaid fences are left for the diagram renderer. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Rendered fixture comparison<br>Blood: `blood/pkg/page/chart_tests.blood` checks the two Copy targets and their original text after failed layout. | works |
| READ-71 | Sanitize author HTML before display. | `app/src/renderer/author-html.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/inert_documents.py` checks inert markup, refused activation, the exact link list and an encoded local image beside denied inputs. | works |
| READ-72 | Javascript: links are not linked. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/inert_documents.py` checks inert markup, refused activation, the exact link list and an encoded local image beside denied inputs. | works |
| READ-73 | KaTeX cannot emit active links. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/inert_documents.py` checks inert markup, refused activation, the exact link list and an encoded local image beside denied inputs. | works |
| READ-74 | Code fence info strings are escaped in the label. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Rendered fixture comparison<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and omission of the HTML label. Native label rendering remains open. | partly |
| READ-75 | Relative images resolve against the document folder. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/inert_documents.py` checks inert markup, refused activation, the exact link list and an encoded local image beside denied inputs. | works |
| READ-76 | Encoded reserved filename characters are not encoded twice. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/inert_documents.py` checks inert markup, refused activation, the exact link list and an encoded local image beside denied inputs. | works |
| READ-77 | Preserve remote image URLs when remote images are enabled. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: Offline by design. No document can enable downloads. | missing |
| READ-78 | Unsaved documents emit no relative image path. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: Requires unsaved document path handling. | missing |
| READ-79 | Duplicate headings retain their resolved suffixes across cache hits. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/reader_edits.py` checks duplicate suffixes across repeated link checks, editing a preceding heading, undo and both changed reference destinations. | works |
| READ-80 | Inserting a duplicate updates a heading whose source did not change. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/reader_edits.py` checks duplicate suffixes across repeated link checks, editing a preceding heading, undo and both changed reference destinations. | works |
| READ-81 | Reference destination edits invalidate resolved links and images. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/reader_edits.py` checks duplicate suffixes across repeated link checks, editing a preceding heading, undo and both changed reference destinations. | works |
| READ-82 | Footnote numbering and definitions follow the full document. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/reader_edits.py` checks repeated references, reversed definition order and a changed definition. | works |
| READ-83 | Footnote sections stay balanced inside a single patchable block. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Keep complete footnotes after edits. | not applicable: old internals |
| READ-84 | Editing one ordinary block preserves unrelated block keys. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Keep unrelated passages stable. | not applicable: old internals |
| READ-85 | A stalled clock cannot leave truncated highlighting in the caches. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/markdown.test.ts` | Fixture test<br>Blood: `blood/app/proof/read_fences.py` checks complete static code runs. Clock interruption remains open. | partly |
| READ-86 | Every editor surface puts the end of the metadata block in the same place, at any length. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Fixture test<br>Blood: Needs editor metadata and Live Preview checks. | missing |
| READ-87 | Documents without a closed block have no metadata. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Fixture test<br>Blood: `blood/pkg/page/summary_tests.blood` checks title fallback, selection ranges, reference destinations, scalar counts and the UTF-16 limit. | works |
| READ-88 | Keep the metadata boundary accurate after edits without slowing ordinary typing. | `app/src/renderer/metadata.ts` `app/src/renderer/live.ts`<br>`app/test/metadata.test.ts` | Fixture test<br>Blood: Needs editor metadata and Live Preview checks. | missing |
| READ-89 | An edited dash fence starts and ends the editor metadata fold. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Interaction test<br>Blood: Needs editor metadata and Live Preview checks. | missing |
| READ-90 | A single-word footnote definition has the same Live styling as its reference. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Headless picture<br>Blood: Needs editor metadata and Live Preview checks. | missing |
| READ-91 | Read, Live, block commands and task ordinals agree about leading YAML. | `app/src/renderer/metadata.ts` `app/src/shared/frontmatter-fence.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/pane.ts`<br>`app/test/metadata.test.ts` | Fixture test<br>Blood: Needs editor metadata and Live Preview checks. | missing |
| READ-92 | Selection uses original parser ranges, including selections inside code and YAML. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: `blood/pkg/page/summary_tests.blood` checks title fallback, selection ranges, reference destinations, scalar counts and the UTF-16 limit. | works |
| READ-93 | Rendered selection counts literal prose without reparsing it as Markdown. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: Needs literal selection and footnote count comparisons. | missing |
| READ-94 | Reference-link labels are destinations rather than prose. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: `blood/pkg/page/summary_tests.blood` checks title fallback, selection ranges, reference destinations, scalar counts and the UTF-16 limit. | works |
| READ-95 | Footnote labels use the same approximate Markdown count as other prose. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: Needs literal selection and footnote count comparisons. | missing |
| READ-96 | Emoji and other astral characters count once each. | `app/src/shared/prose-count.ts` `app/src/renderer/pane.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: `blood/pkg/page/summary_tests.blood` checks title fallback, selection ranges, reference destinations, scalar counts and the UTF-16 limit. | works |
| READ-97 | Keep prose counts equal to a fresh count after edits and selection changes. | `app/src/shared/prose-count.ts` `app/src/renderer/prose-counter.ts`<br>`app/test/prose-count.test.ts` | Fixture test<br>Blood: `blood/app/proof/reader_edits.py` compares exact footer counts after editing and undo. `blood/app/proof/reader_keys.py` checks the selected count. | works |
| READ-98 | Keep a space between component labels and subsequent text in static output. | `app/src/renderer/author-html.ts` `app/src/shared/static-assets.ts` `app/src/renderer/pane.ts`<br>`app/test/render-ux.test.ts` | Rendered fixture comparison<br>Blood: Static component output belongs to the MDX pass. | missing |
| READ-99 | Renderer retains code DOM and protects lazy diagram generations. | `app/src/main/markdown.ts` `app/src/renderer/pane.ts`<br>`app/test/renderer-behavior.test.ts` | Keep diagrams current and code selections intact. | not applicable: old internals |
| READ-100 | Double-click editable Read prose to enter the preferred editor at the start of the clicked block. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| READ-101 | Ignore that double-click on links, controls, images, preformatted code and deletion marks, during transitions and in read-only files. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/pkg/page/select_tests.blood` and `blood/app/proof/reader_keys.py` cover code, links and read-only text. Transition and deletion hits remain open. | partly |
| READ-102 | Toggle wrapping for a single code block without changing Source wrapping. Expose the pressed state. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/pkg/page/READER.md` | works |
| READ-103 | Strip one final newline on Copy Code. Show confirmation on success and report a failed copy. | `app/src/renderer/pane.ts` | Clipboard comparison<br>Blood: Needs newline and failed clipboard checks. | missing |
| READ-104 | Click the displayed image or diagram to switch between fit and actual size. | `app/src/renderer/read-image-view.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-105 | Show Large file (counts off) when statistics exceed the limit. Explain the limit in the tooltip. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/pkg/page/summary_tests.blood` checks the count cutoff. Tooltip remains open. | partly |
| READ-106 | Click the backdrop to dismiss the viewer. Use + or = to enlarge, - or _ to shrink and 0 to fit. | `app/src/renderer/read-image-view.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-107 | Show diagram source and expandable error Details with the failing line when available. Disable links and images inside diagrams. | `app/src/renderer/diagrams.ts` | Interaction test<br>Blood: `blood/pkg/diagram/diagram_tests.blood` | partly |
| READ-108 | Highlight Read fences for javascript/js/cjs/mjs, typescript/ts/cts/mts, jsx, tsx, html, css, scss, less, json, jsonc, json5, xml/svg/rss/xsl/plist. | `app/src/main/markdown.ts` | Syntax fixture comparison<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-109 | Highlight Read fences for vue, svelte, astro, graphql/gql, http, shellscript/sh/bash/zsh/shell, shellsession/console, powershell/ps/ps1/pwsh, bat/batch/cmd, fish, yaml/yml, toml. | `app/src/main/markdown.ts` | Syntax fixture comparison<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-110 | Highlight Read fences for ini/properties/cfg/conf, dotenv/env, docker/dockerfile, hcl/tf/terraform, nix, nginx, cmake, make/makefile, diff/patch, python/py/py3/python3, rust/rs, go. | `app/src/main/markdown.ts` | Syntax fixture comparison<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-111 | Highlight Read fences for c/h, cpp/c++/cc/cxx/hpp/hh, csharp/cs/c#, java, kotlin/kt/kts, swift, objective-c/objc, ruby/rb, php, zig, lua, elixir/ex/exs. | `app/src/main/markdown.ts` | Syntax fixture comparison<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-112 | Highlight Read fences for erlang/erl, haskell/hs, ocaml/ml, scala, clojure/clj/cljs/cljc, dart, r, julia/jl, solidity/sol, asm, wasm/wat/wast, groovy. | `app/src/main/markdown.ts` | Syntax fixture comparison<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-113 | Highlight Read fences for perl/pl, sql, prisma, proto/protobuf, regexp/regex, csv, markdown/md, mdx, latex/tex, typst/typ, git-commit, git-rebase. | `app/src/main/markdown.ts` | Syntax fixture comparison<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-114 | Highlight log fences in Read. | `app/src/main/markdown.ts` | Syntax fixture comparison<br>Blood: `blood/app/proof/read_fences.py` checks native syntax colors for 138 fence names, identical alias runs, plain fallbacks and inert labels. | works |
| READ-115 | Show a 1.5 px reading progress bar when scrolled. Keep it empty if the document has at most 24 px to scroll. | `app/src/renderer/pane.ts` `app/src/renderer/style.css` `app/src/renderer/app.ts` | Interaction test<br>Blood: `blood/app/notes_tests.blood` checks hover, crossing and idle deadlines and the progress bar geometry. | works |
| READ-116 | Offer selectable footnote text without buttons, return links or duplicate math. Gather up to 500 UTF-16 units, collapse whitespace and ellipsize to 360. | `app/src/renderer/footnote-preview.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks plain popups. Selection and long note truncation remain open. | partly |
| READ-117 | Show image dimensions and the alt text or title. Hide navigation for one image. Cycle only loaded, laid-out images in the same scroller. | `app/src/renderer/read-image-view.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks dimensions, alt text and two loaded images. Single-image controls still need inspection. | partly |
| READ-118 | If reloading an image fails, draw the loaded copy scaled to fit 16,384 px per side and about 16,777,216 pixels in total. | `app/src/renderer/read-image-view.ts` | Interaction test<br>Blood: Needs a failed reload with a retained image. | missing |
| READ-119 | In writable Read, Command+L toggles the focused task or the first task intersecting the selection. Ignore nested lists when testing the parent. | `app/src/renderer/pane.ts` `app/src/main/main.ts` | Interaction test<br>Blood: `blood/app/proof/reader_keys.py` checks keyboard and pointer actions, scroll offsets, notes, counts and task bytes. | works |
| READ-120 | Limit math macro expansion to 1,000 and user-specified dimensions to 20 em. Show invalid math with Copy Source. | `app/src/shared/github-math.ts` `app/src/renderer/diagrams.ts` | Math fixture test<br>Blood: `blood/pkg/page/chart_tests.blood` checks invalid formula source. Expansion and dimension bounds remain open. | partly |
| READ-121 | Classify local image URLs over 8,192 UTF-16 units as blocked. Distinguish missing files and missing parent directories from denied access. | `app/src/main/main.ts` `app/src/renderer/pane.ts` | Image fixture test<br>Blood: `blood/app/proof/picture_choices.py` | works |

## GitHub fidelity

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| GH-01 | Render the five GitHub alert types NOTE, TIP, IMPORTANT, WARNING and CAUTION. | `app/src/shared/markdown-parser.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture<br>Blood: `blood/pkg/page/READER.md` | works |
| GH-02 | Give duplicate heading slugs numeric suffixes starting at -1. | `app/src/shared/markdown-parser.ts` `app/src/shared/render-core.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Rendered fixture comparison<br>Blood: `blood/pkg/markdown/extras_tests.blood` | works |
| GH-03 | Render task list controls. | `app/src/shared/task-list.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/pane.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture<br>Blood: `blood/pkg/page/READER.md` | works |
| GH-04 | Preserve nested Markdown inside details disclosures. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture<br>Blood: `blood/pkg/page/READER.md` | works |
| GH-05 | Resolve light-only and dark-only image fragments against appearance. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture<br>Blood: `blood/app/proof/github.py` | works |
| GH-06 | Select picture sources for the active color scheme. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Headless picture<br>Blood: `blood/app/proof/github.py` | works |
| GH-07 | Preserve encoded equals signs in bare query strings. | `app/src/shared/render-core.ts` `app/src/shared/github-extensions.ts`<br>`app/test/github-fidelity.test.ts` `app/test/markdown.test.ts` | Rendered fixture comparison<br>Blood: `blood/app/proof/github.py` | works |
| GH-08 | Compare normalized rendering with the pinned README corpus. | `app/src/shared/render-core.ts`<br>`app/test/corpus.test.ts` | Data-driven test<br>Blood: `blood/app/proof/github_articles.py` | works |
| GH-09 | Render the GitHub fixture set through the browser harness for comparison. | `app/src/shared/render-core.ts`<br>`app/test/dom-runner.ts` `app/test/github-fidelity-dom.test.ts` | Rendered fixture comparison<br>Blood: `blood/app/proof/github.py` | partly |
| GH-10 | GitHub corpus reports semantic gaps without refreshing references. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/corpus.test.ts` | Rendered fixture comparison<br>Blood: `blood/app/proof/github_articles.py` | works |
| GH-11 | File-page extraction accepts article and embedded richText, rejects missing or truncated content. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/corpus.test.ts` | Rendered fixture comparison<br>Blood: `blood/app/proof/github_articles.py` | works |
| GH-12 | Preserve picture media queries during sanitization. | `app/src/shared/render-core.ts`<br>`app/test/github-fidelity-dom.test.ts` | Rendered fixture comparison<br>Blood: `blood/app/proof/github.py` | partly |
| GH-13 | GFM keeps punctuation and recognizes www and extended email without fuzzy domains. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: `blood/pkg/markdown/extras_tests.blood` | partly |
| GH-14 | Single and double tilde delimiters pair by length and leave longer runs literal. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-15 | GFM table cells preserve Unicode space, escaped pipes and padding. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: `blood/pkg/markdown/ranges_tests.blood` | partly |
| GH-16 | Parsed heading text uses github-slugger Unicode and collision rules. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: `blood/pkg/markdown/extras_tests.blood` | partly |
| GH-17 | Unicode emoji expand from GitHub aliases while code and custom images stay text. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: `blood/pkg/markdown/extras_tests.blood` | partly |
| GH-18 | All GitHub math forms render with source annotations and isolated macros. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: `blood/pkg/markdown/extras_tests.blood` | partly |
| GH-19 | Double-dollar math followed by text at the start of a paragraph stays text, as on GitHub. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-20 | References share URL resolution and footnotes preserve first-use order and repeated backrefs. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: `blood/pkg/markdown/ranges_tests.blood` | partly |
| GH-21 | Frontmatter becomes inert GitHub tables with bounded YAML aliases and escaped values. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: `blood/pkg/markdown/extras_tests.blood` | partly |
| GH-22 | Plain-delimited TeX preserves escaped currency symbols. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-23 | Escaped-dollar math keeps paired emphasis delimiters as TeX. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-24 | Escaped-dollar math cannot consume a Markdown link or code span. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-25 | Bare URLs retain query entities and leave closing quotes outside the anchor. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-26 | An encoded equals sign stays in a bare URL query. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: `blood/app/proof/github.py` | works |
| GH-27 | An unsupported XMPP address stays literal. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-28 | GFM table cells retain Unicode spaces inside parsed containers. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-29 | A heading with the footnote label text keeps a distinct fragment. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-30 | Warm footnote blocks use the current document's label ID. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-31 | A math fence with extra info retains its ordinary code controls. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-32 | GitHub file previews recognize space-padded frontmatter fences. | `app/src/shared/render-core.ts` `app/src/shared/url-resolver.ts`<br>`app/test/github-fidelity.test.ts` | Rendered fixture comparison<br>Blood: `blood/app/proof/github.py` | works |
| GH-33 | Inline math preserves candidate order as mixed plain and code spans scale. | `app/src/shared/github-math.ts` `app/src/shared/render-core.ts`<br>`app/test/github-math-scaling.test.ts` | Rendered fixture comparison<br>Blood: No mapped proof | missing |
| GH-34 | Static fixtures match direct imports across repeated and reversed render orders. | `app/src/shared/render-browser.ts` `app/src/shared/render-core.ts`<br>`app/test/render-highlighting.test.ts` | Keep rendering independent of open order. | not applicable: old internals |

## MDX

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| MDX-01 | Keep JSX components inert. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| MDX-02 | Never evaluate expressions. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx_output.py` | works |
| MDX-03 | Never execute imports or exports. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx_output.py` | works |
| MDX-04 | Show escaped source with "Nested MDX shown as source" beyond 128 nested JSX elements. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx_output.py` | works |
| MDX-05 | Keep the fallback source editable. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/mdx-preview.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx_output.py` | works |
| MDX-06 | Parse MDX ranges without building a preview for Source edits. | `app/src/main/render-worker.ts` `app/src/renderer/editor.ts`<br>`app/test/mdx-syntax.test.ts` `app/test/mdx-ranges.test.ts` | Keep MDX editing and prose counts responsive. | not applicable: old internals |
| MDX-07 | Parse ranges without a full preview for Live edits. | `app/src/main/render-worker.ts` `app/src/renderer/editor.ts`<br>`app/test/mdx-syntax.test.ts` `app/test/mdx-ranges.test.ts` | Keep MDX editing and prose counts responsive. | not applicable: old internals |
| MDX-08 | Render MDX in Side by side. | `app/src/main/render-worker.ts` `app/src/renderer/editor.ts`<br>`app/test/mdx-syntax.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx` | partly |
| MDX-09 | Use JSX comments for Command+/ in MDX. | `app/src/main/render-worker.ts` `app/src/renderer/editor.ts`<br>`app/test/mdx-syntax.test.ts` `app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx` | works |
| MDX-10 | Open uppercase .MDX for editing and return to Read. | `app/src/renderer/editor.ts`<br>`app/test/editor-regressions.js` `app/test/editor-smoke.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx` | works |
| MDX-11 | Match development MDX ranges in production builds. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/bundle-production.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_compare` | works |
| MDX-12 | Frontmatter and MDX reuse parser source ranges. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/block-changes.test.ts` | Keep MDX editing and prose counts responsive. | not applicable: old internals |
| MDX-13 | In each theme, MDX and alert titles meet 4.5:1 in both reading styles. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/daily-driver-logic.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-14 | The comment command writes valid MDX in an MDX document and HTML comments elsewhere. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx` | works |
| MDX-15 | Opening the editor does not load markdown-it or the MDX parser. | `app/src/shared/mdx-preview.ts`<br>`app/test/editor-closure.test.ts` | Keep MDX editing and prose counts responsive. | not applicable: old internals |
| MDX-16 | Tab snapshots retain folds and MDX ranges mapped to the current text. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/editor-history.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-17 | A tab that comes back keeps its folds and has MDX ranges for its current text. | `app/src/main/markdown.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-18 | An inline MDX expression or element does not stop formatting its line. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/inline-commands.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-19 | Bold skips MDX imports and JSX lines while formatting Markdown children. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/inline-commands.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-20 | Real Live math widgets use Read extraction and reject code, metadata, destinations and MDX. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/live-widget-state.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-21 | MDX heading fragments use visible text inside static JSX. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/local-links.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-22 | Only .mdx files are preprocessed. | `app/src/main/markdown.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/markdown.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_tests.blood` | partly |
| MDX-23 | Hides multiline ESM and comments, preserving ordinary Markdown and code fences. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_tests.blood` | partly |
| MDX-24 | Renders nested and inline components with Markdown children and escaped expression tokens. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx_output.py`, `blood/pkg/page/mdx_tests.blood` | partly |
| MDX-25 | Component blocks retain the complete original source range. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_compare` | partly |
| MDX-26 | Multiline inline JSX and expressions keep their surrounding paragraph. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_tests.blood` | partly |
| MDX-27 | Lowercase HTML uses author nodes with static attributes only and no className mapping. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-28 | Style and script bodies disappear, and attributes cannot spoof app markup. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-29 | Incomplete MDX exposes an escaped failing range and recovers after closing. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx_output.py`, `blood/pkg/page/mdx_tests.blood` | partly |
| MDX-30 | Frontmatter stays visible as metadata with BOM and bare CR line endings. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-31 | Maps BOM, CRLF, bare CR and astral source offsets to CodeMirror positions. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-32 | Render math in MDX exactly as in Markdown. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-33 | Math inside components preserves expressions outside math and source positions. | `app/src/shared/mdx-preview.ts` `app/src/shared/render-core.ts` `app/src/renderer/mdx-positions.ts`<br>`app/test/mdx-preview.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-34 | Parses a synthetic Astro post without executing or removing its source. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_compare` | partly |
| MDX-35 | ESM includes multiline imports and exports at their exact positions. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_compare` | partly |
| MDX-36 | Tag and attribute names and attribute expressions come from tokens. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_compare` | partly |
| MDX-37 | Nested components, lowercase HTML, and fragments have complete element ranges. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_compare` | partly |
| MDX-38 | Frontmatter, inline code, and backtick and tilde fences are not MDX. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_tests.blood` | partly |
| MDX-39 | Math keeps exact offsets without consuming JSX attributes, ESM, escapes or code. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-40 | Comments preserve content and do not confuse strings, code, or JSX attributes. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_compare` | partly |
| MDX-41 | BOM, CRLF, bare CR, astral characters, and no final newline keep UTF-16 offsets. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_compare` | partly |
| MDX-42 | Invalid and incomplete input returns completed ranges and an escaped-source error span. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_tests.blood` | partly |
| MDX-43 | Truncated input never throws. | `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-ranges.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-44 | Maps source ranges, lines, and highlights through insertions before and inside MDX. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_tests.blood` | partly |
| MDX-45 | Typing plain prose immediately adjacent to a JSX tag is not swallowed into the MDX span. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_tests.blood` | partly |
| MDX-46 | Deletion removes empty ranges and a reparse replaces stale ranges. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_tests.blood` | partly |
| MDX-47 | Nested range membership covers the outer children and works without an extension. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-48 | Simultaneous changes and replacement ranges use the new document coordinates. | `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/mdx-syntax.test.ts` | Data-driven test<br>Blood: `blood/pkg/markdown/mdx_tests.blood` | partly |
| MDX-49 | Plain Markdown is counted without loading the MDX parser. | `app/src/shared/prose-count.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/prose-count.test.ts` | Keep MDX editing and prose counts responsive. | not applicable: old internals |
| MDX-50 | MDX syntax is skipped and the Markdown inside an element is still checked. | `app/src/renderer/mdx-syntax.ts` `app/src/renderer/spelling.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/spelling-scope.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-51 | Static output supports MDX, file URLs, escaped paths and granted project roots. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/static-html.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mdx_output.py` | partly |
| MDX-52 | MDX tasks skip inert ESM and expressions and include component children. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/shared/mdx-preview.ts`<br>`app/test/tasks.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-53 | Task toggling leaves an incomplete MDX expression alone. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| MDX-54 | Disable task toggles while the MDX parser reports an error. Keep the source available for repairs. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |

## Find

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| FIND-01 | Search literal text case-insensitively by default. | `app/src/renderer/index.html` `app/src/renderer/ui.ts` `app/src/renderer/read-search.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| FIND-02 | Toggle Match case independently. | `app/src/renderer/ui.ts` `app/src/renderer/index.html` `app/src/renderer/read-search.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| FIND-03 | Toggle regular expressions. | `app/src/renderer/ui.ts` `app/src/renderer/index.html` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| FIND-04 | Reject patterns longer than 512 characters. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-05 | Spend at most 2,000,000 units preparing regex search, charging text length plus 16 per visited node. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: The reader uses per-chunk timeouts and lacks separate runtime and failure messages. | missing |
| FIND-06 | Apply one 750 ms deadline across collection, matching and highlights. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: The reader uses per-chunk timeouts and lacks separate runtime and failure messages. | missing |
| FIND-07 | Report more than 5,000 regex matches. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-08 | Retire the regex worker after 10 seconds idle. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Keep later searches responsive. | not applicable: old internals |
| FIND-09 | Restore the current match when reopening the same query. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-10 | Reuse the closed query with Command+G. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| FIND-11 | Reveal matches inside closed disclosures. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-12 | Display the current result and total. | `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts`<br>`app/test/engine-upgrades-dom.test.ts` `app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/app/proof/patterns` | works |
| FIND-13 | Use Command+Option+E to put selected text on the Mac Find pasteboard. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Clipboard comparison<br>Blood: The reader has no shared Find pasteboard. | missing |
| FIND-14 | Find the previous match with Command+Shift+G. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/patterns` | works |
| FIND-15 | Open Find and Replace with Command+Option+F while editing. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| FIND-16 | Replace the current match. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_native.py` replaces the current match and checks undo. | works |
| FIND-17 | Replace all matches. | `app/src/main/find-pasteboard.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-menu.test.ts` `app/test/daily-driver-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| FIND-18 | Route undo to the focused Find field. | `app/src/renderer/pane.ts` `app/src/renderer/read-search.ts`<br>`app/test/daily-driver-dom.test.ts` | Data-driven test<br>Blood: Field undo and retained selection still need native focus tests. | missing |
| FIND-19 | Prevent formatting the retained document selection while Find has focus. | `app/src/renderer/pane.ts` `app/src/renderer/read-search.ts`<br>`app/test/daily-driver-dom.test.ts` | Data-driven test<br>Blood: Field undo and retained selection still need native focus tests. | missing |
| FIND-20 | Match literal text across inline formatting boundaries. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-21 | Normalize whitespace in prose searches. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-22 | Keep whitespace literal in code searches. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-23 | Restore Read focus on Escape. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-24 | Keep the Find field focused while typing. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-25 | Retain the regex toggle across sessions. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: Pattern mode lives in the current pane. | missing |
| FIND-26 | Keep highlights clear of the floating Find bar. | `app/src/renderer/read-search.ts` `app/src/renderer/ui.ts`<br>`app/test/ux-app.test.ts` `app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: The painted ranges still need a geometry check. | missing |
| FIND-27 | Native Find menu commands reach the renderer. | `app/src/renderer/read-search.ts`<br>`app/test/daily-driver-menu.test.ts` | Data-driven test<br>Blood: `blood/app/proof/patterns` | works |
| FIND-28 | Fold All Sections preserves text and Find reveals its selected match. | `app/src/renderer/folding.ts` `app/src/renderer/read-search.ts`<br>`app/test/folding.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_native.py` verifies reveal after Fold All in Source. Read lacks Fold All. | missing |
| FIND-29 | Remember Match case when reopening Find. | `app/src/renderer/app.ts` `app/src/renderer/motion.ts` `app/src/renderer/settings.ts` `app/src/renderer/read-search.ts`<br>`app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-30 | Reveal Read Find results without changing the original Markdown. | `app/src/renderer/pane.ts` `app/src/main/markdown.ts` `app/src/renderer/read-search.ts`<br>`app/test/r2-reading.test.ts` | Data-driven test<br>Blood: `blood/app/proof/find_read.py` | works |
| FIND-31 | Read history, Find and code copy survive interaction with a mounted document. | `app/src/main/markdown.ts` `app/src/renderer/read-search.ts`<br>`app/test/read-interaction-dom.test.ts` | Data-driven test<br>Blood: History and private code copy need a combined test. | missing |
| FIND-32 | Highlight every matching range inside the active Read pane. | `app/src/main/markdown.ts` `app/src/renderer/read-search.ts`<br>`app/test/ux-app.test.ts` | Data-driven test<br>Blood: The painted ranges still need a geometry check. | missing |
| FIND-33 | From Read, switch to editing before opening Replace or Go to Line. Refuse Replace on read-only text. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: Editor entry, count limits and timing need native checks. | missing |
| FIND-34 | Report the selected editor match and total, cap totals at 1000+ and show only the count without a matching selection. | `app/src/renderer/editor-find-count.ts` | Interaction test<br>Blood: Editor entry, count limits and timing need native checks. | missing |
| FIND-35 | Delay an editor recount after edits by 150 ms. Show Searching after 150 ms of pending Read regex search. | `app/src/renderer/editor-find-count.ts` `app/src/renderer/ui.ts` | Timed fixture test<br>Blood: Editor entry, count limits and timing need native checks. | missing |
| FIND-36 | Mark a failed regex query invalid. Distinguish invalid syntax, oversized input, excessive runtime and search failure. | `app/src/renderer/ui.ts` `app/src/renderer/read-search.ts` `app/src/renderer/read-find-worker.ts` | Fixture test<br>Blood: The reader uses per-chunk timeouts and lacks separate runtime and failure messages. | missing |
| FIND-37 | Reject writes to the Find pasteboard above 65,536 UTF-16 units. | `app/src/main/main.ts` `app/src/main/find-pasteboard.ts` | Clipboard comparison<br>Blood: The reader has no shared Find pasteboard. | missing |
| FIND-38 | Seed Find with a single-line selection up to 200 UTF-16 units. Otherwise read the Mac Find pasteboard. | `app/src/renderer/pane.ts` `app/src/main/find-pasteboard.ts` | Clipboard comparison<br>Blood: The reader has no shared Find pasteboard. | missing |
| FIND-39 | Start a fresh Read search at the first visible match or fall back to the first match. | `app/src/renderer/ui.ts` | Interaction test<br>Blood: The first visible row can start inside a block. | missing |
| FIND-40 | Use Command+F to open Find, Command+G for next and Command+Shift+G for previous. | `app/src/shared/commands.ts` `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/app/proof/patterns` | works |

## Outline and navigation

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| NAV-01 | Open Outline from the pane footer. | `app/src/renderer/index.html` `app/src/renderer/pane.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| NAV-02 | Mark the current heading. | `app/src/renderer/pane.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-03 | Sample at most 120 heading markers on the rail. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-04 | Display levels 1 through 3 on the rail by default. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-05 | Show viewport position on the rail. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test<br>Blood: The rail lacks viewport, tooltip and scrub controls. | missing |
| NAV-06 | Jump to a heading with Enter or Space. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/proof/nav_read.py` uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures. | works |
| NAV-07 | Move rail focus with Up, Down, Home and End. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/proof/nav_read.py` uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures. | works |
| NAV-08 | Copy a heading link from an outline result with Command+Shift+C. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-dom.test.ts` `app/test/outline-rail.test.ts` | Clipboard comparison<br>Blood: `blood/app/proof/routes.py` | works |
| NAV-09 | Open local Markdown links inside the app. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| NAV-10 | Reveal enclosing disclosures when jumping to a heading. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: `blood/app/proof/nav_read.py` uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures. | works |
| NAV-11 | Show destinations in the footer on hover or focus. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: Destination previews and link actions need native menu checks. | missing |
| NAV-12 | Show local destinations relative to the document. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: Destination previews and link actions need native menu checks. | missing |
| NAV-13 | Copy a heading link from its button. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Clipboard comparison<br>Blood: Destination previews and link actions need native menu checks. | missing |
| NAV-14 | Offer repository-relative heading links inside Git. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Clipboard comparison<br>Blood: Destination previews and link actions need native menu checks. | missing |
| NAV-15 | Restore the prior location on Back. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| NAV-16 | Revisit it on Forward. | `app/src/renderer/reader-link.ts` `app/src/renderer/pane.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| NAV-17 | Sample up to 24 blocks without headings. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/proof/nav_read.py` uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures. | works |
| NAV-18 | Use the shallowest headings if all exceed the configured depth. | `app/src/renderer/outline-model.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-19 | Open Tasks from footer progress. | `app/src/renderer/pane.ts`<br>`app/test/tasks.test.ts` `app/test/read-interaction-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/nav_read.py` uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures. | works |
| NAV-20 | Label Read tasks Open or Done with up to 120 characters from the first line. | `app/src/renderer/pane.ts`<br>`app/test/tasks.test.ts` `app/test/read-interaction-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/nav_read.py` uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures. | works |
| NAV-21 | Jump to a selected task. | `app/src/renderer/pane.ts`<br>`app/test/tasks.test.ts` `app/test/read-interaction-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/nav_read.py` uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures. | works |
| NAV-22 | Skip fenced examples in the editor task picker. | `app/src/renderer/pane.ts`<br>`app/test/tasks.test.ts` `app/test/read-interaction-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/nav_read.py` uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures. | works |
| NAV-23 | Copy the link destination. | `app/src/main/context-menu.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/native-context.test.ts` | Clipboard comparison<br>Blood: Destination previews and link actions need native menu checks. | missing |
| NAV-24 | Offer Open in New Tab on a local Markdown or .txt file link. | `app/src/main/context-menu.ts` `app/src/main/files.ts`<br>`app/test/native-context.test.ts` | Data-driven test<br>Blood: Destination previews and link actions need native menu checks. | missing |
| NAV-25 | Editor outline labels omit formatting and container marks. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: Formatted headings need an editor label check. | missing |
| NAV-26 | Preserve the outline rail in light, dark and forced colors. | `app/src/renderer/outline-rail.ts` `app/src/main/markdown.ts`<br>`app/test/outline-dom.test.ts` | Data-driven test<br>Blood: Theme and forced-color checks remain open. | missing |
| NAV-27 | Outline filters levels, preserves duplicate identities and samples the complete document. | `app/src/renderer/outline-rail.ts` `app/src/renderer/outline-model.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-28 | Outline falls back to the shallowest heading level present when all headings exceed maxLevel. | `app/src/renderer/outline-rail.ts` `app/src/renderer/outline-model.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-29 | Heading-free documents sample block identities, while empty documents have no rail. | `app/src/renderer/outline-rail.ts` `app/src/renderer/outline-model.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test<br>Blood: `blood/app/proof/nav_read.py` uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures. | works |
| NAV-30 | Pointer mapping and viewport geometry clamp endpoints and handle short documents. | `app/src/renderer/outline-rail.ts` `app/src/renderer/outline-model.ts`<br>`app/test/outline-rail.test.ts` | Data-driven test<br>Blood: The rail lacks viewport, tooltip and scrub controls. | missing |
| NAV-31 | A reload holds the passage being read, and Next Change shows the changed list item. | `app/src/main/markdown.ts` `app/src/main/incremental-blocks.ts` `app/src/main/block-changes.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/reading-anchor-dom.test.ts` | Data-driven test<br>Blood: Requires a watched rewrite. | missing |
| NAV-32 | Treats boundary matches as stronger than generic contains matches. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test<br>Blood: `blood/app/picker_tests.blood` | works |
| NAV-33 | Scores tighter subsequences ahead of looser ones. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test<br>Blood: `blood/app/picker_tests.blood` | works |
| NAV-34 | Normalizes queries and returns substring and subsequence highlight indices. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-35 | Caps top-K at zero and sorts equal scores deterministically. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-36 | Supports multi-token space-separated matching and highlights all matched tokens. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-37 | Rewards camelCase boundaries over generic substring matches. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test<br>Blood: `blood/app/picker_tests.blood` | works |
| NAV-38 | Falls back to 1-edit transposition/typo matching when subsequence matching fails. | `app/src/shared/search-ranking.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/search-ranking.test.ts` | Data-driven test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` | works |
| NAV-39 | Extracts ATX H1 through H6 sections and stops at equal or higher headings. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/summary_tests.blood` | works |
| NAV-40 | Ignores heading-like lines inside backtick and tilde fenced code blocks of matching length. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/summary_tests.blood` | works |
| NAV-41 | Handles Setext H1 and H2 headings as both start and stop boundaries. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/summary_tests.blood` | works |
| NAV-42 | Does not mistake a thematic break after a blank line for a Setext heading. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/summary_tests.blood` | works |
| NAV-43 | Preserves CRLF and CR line endings and respects UTF-8 BOM. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/summary_tests.blood` | works |
| NAV-44 | Handles EOF, trailing blank lines, and empty sections. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/summary_tests.blood` | works |
| NAV-45 | Returns null for out-of-range or non-heading lines. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/summary_tests.blood` | works |
| NAV-46 | Matches rendered block sourceRange[0] offsets in documents with frontmatter. | `app/src/shared/section-slice.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/section-slice.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/summary_tests.blood` | works |
| NAV-47 | In each theme, document controls, outline, change marks and code labels meet AA. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts` `app/src/renderer/outline-rail.ts`<br>`app/test/themes.test.ts` | Contrast measurement<br>Blood: Theme and forced-color checks remain open. | missing |
| NAV-48 | Hover or focus a rail marker to show its label. Clear it on pointer exit unless focus or a drag holds it. | `app/src/renderer/outline-rail.ts` | Interaction test<br>Blood: The rail lacks viewport, tooltip and scrub controls. | missing |
| NAV-49 | Scroll the document with the wheel over the rail, using 24 px per line or one viewport per page. Leave Control-wheel alone. | `app/src/renderer/outline-rail.ts` | Interaction test<br>Blood: The rail lacks viewport, tooltip and scrub controls. | missing |
| NAV-50 | Click the rail background to jump proportionally. Scrub after more than 3 px of vertical movement and stop on pointer cancellation. | `app/src/renderer/outline-rail.ts` | Interaction test<br>Blood: The rail lacks viewport, tooltip and scrub controls. | missing |
| NAV-51 | Report empty Outline and Tasks lists, a missing task or heading, a missing local document and either end of navigation history. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: Empty and stale targets need separate messages. | missing |
| NAV-52 | Copy Section takes the original Markdown through its subheadings. Distinguish missing source from clipboard failure. | `app/src/renderer/pane.ts` `app/src/shared/section-slice.ts` | Clipboard comparison<br>Blood: `blood/pkg/page/READER.md`. Clipboard failure and unavailable source need separate checks. | partly |
| NAV-53 | Use Command+Option+Shift+O for Outline and Command+[ or Command+] for Back or Forward. | `app/src/shared/commands.ts` `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/app/proof/routes.py` | works |
| NAV-54 | After scrolling past 48 px, show the last two levels of the current heading path. Click the path to open Outline. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No clickable heading path. | missing |
| NAV-55 | Show completed and total task counts and rounded progress. Hide the button with no tasks and skip editor counts above 2,000,000 UTF-16 units. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: The footer still lacks rounded progress. | missing |
| NAV-56 | Prefix the rail tooltip with the heading level and truncate labels after 180 UTF-16 units with an ellipsis. | `app/src/renderer/outline-rail.ts` | Interaction test<br>Blood: The rail lacks viewport, tooltip and scrub controls. | missing |
| NAV-57 | Copy a heading fragment up to 8,192 UTF-16 units from noneditable content. Escape percent signs, #, question marks and whitespace in its repository path. | `app/src/main/main.ts` | Clipboard comparison<br>Blood: Destination previews and link actions need native menu checks. | missing |
| NAV-58 | After a rewrite, look up to 40 blocks in either direction for a surviving passage. Prefer the later neighbor in a tie. Stop adjusting when the reader scrolls. | `app/src/renderer/reading-anchor.ts` | Interaction test<br>Blood: Requires a watched rewrite. | missing |

## Tabs, windows and split panes

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| TAB-01 | Put tabs across the top by default. | `app/src/shared/config-schema.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-02 | Show full paths in tab tooltips. | `app/src/shared/tab-presentation.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-03 | For ordinary labels longer than ten UTF-16 units, keep the last seven visible after the ellipsis. | `app/src/shared/tab-labels.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-04 | Cap ordinary horizontal tabs at 225 px. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-05 | Share an 18 px slot between dirty dot and close control. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: Native strip geometry differs. Narrow mode and appearance controls need checks. | missing |
| TAB-06 | Reserve 27 px of trailing drag space. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: Native strip geometry differs. Narrow mode and appearance controls need checks. | missing |
| TAB-07 | Use a 34 px title bar with 28 px rows. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: Native strip geometry differs. Narrow mode and appearance controls need checks. | missing |
| TAB-08 | Collapse modes to a menu at 679 px or narrower. | `app/src/renderer/style.css`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: Native strip geometry differs. Narrow mode and appearance controls need checks. | missing |
| TAB-09 | Hide Aa at 514 px or narrower. | `app/src/renderer/style.css`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: Native strip geometry differs. Narrow mode and appearance controls need checks. | missing |
| TAB-10 | Resize the sidebar by dragging. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: The native strip has no vertical sidebar. | missing |
| TAB-11 | Reset it to 180 px on double-click. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: The native strip has no vertical sidebar. | missing |
| TAB-12 | Clamp sidebar width to 140 through 420 px. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: The native strip has no vertical sidebar. | missing |
| TAB-13 | Reveal Zen controls after 80 ms at the 6 px edge. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: Zen reveal timing, focus and compact labels remain open. | missing |
| TAB-14 | Reorder tabs by dragging. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-15 | Cancel a drag with Escape. | `app/src/renderer/app.ts` `app/src/renderer/tab-bar.ts`<br>`app/test/tab-design.test.ts` `app/test/tab-sidebar.test.ts` `app/test/app-chrome.test.ts` | By hand<br>Blood: Drag cancellation and pin transitions are absent. | missing |
| TAB-16 | Focus an existing tab for the same file through a different path. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: Open policy and aliases need file handling work. | missing |
| TAB-17 | Retain the opened alias on the tab. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: Open policy and aliases need file handling work. | missing |
| TAB-18 | Reopen pinned paths lazily after the requested launch file. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: Launch restore does not load missing and slow pins independently. | missing |
| TAB-19 | Protect pins from ordinary bulk close. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: `blood/app/proof/routes.py` checks order, surviving paths and pin protection. The horizontal strip offers Close Tabs to the Right. | works |
| TAB-20 | Close other unpinned tabs. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: `blood/app/proof/routes.py` checks order, surviving paths and pin protection. The horizontal strip offers Close Tabs to the Right. | works |
| TAB-21 | Close unpinned tabs to the right or below. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: `blood/app/proof/routes.py` checks order, surviving paths and pin protection. The horizontal strip offers Close Tabs to the Right. | works |
| TAB-22 | Restore the last closed saved path with Command+Shift+T for this session. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: `blood/pkg/page/READER.md` | works |
| TAB-23 | Restore remembered reading position unless given a line or heading. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: Needs file moves, reload or launch-state checks. | missing |
| TAB-24 | Move a tab to a new window. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-25 | Split two document panes left and right. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-26 | Stack two document panes vertically. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: Reader panes only split left and right. | missing |
| TAB-27 | Focus the other pane with Command+Option+Right. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-28 | Return to the last active tab with Command+Shift+F6. | `app/src/renderer/app.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` `app/test/pinned-tabs.test.ts` `app/test/pin-restore.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-29 | Move the pane divider by 4 percentage points per arrow press. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand<br>Blood: `blood/app/proof/tab_panes.py` checks both readers, divider geometry and Toggle Task in Read. | works |
| TAB-30 | Reset pane proportions to 50 percent with Home. | `app/src/renderer/pane.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand<br>Blood: `blood/app/proof/tab_panes.py` checks both readers, divider geometry and Toggle Task in Read. | works |
| TAB-31 | List applicable menu commands and shortcuts in the palette. | `app/src/main/menu.ts` `app/src/renderer/app.ts`<br>`app/test/writing-discovery.test.ts` `app/test/menu-state.test.ts` | By hand<br>Blood: `blood/pkg/page/READER.md`. The complete palette and shortcut inventory remains open. | partly |
| TAB-32 | In Read, hide ordinary writing commands from the palette but allow Toggle Task on writable text. | `app/src/renderer/pane.ts` `app/src/main/main.ts`<br>`app/test/writing-discovery.test.ts` `app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_panes.py` checks both readers, divider geometry and Toggle Task in Read. | works |
| TAB-33 | Route commands to the active pane. | `app/src/main/menu.ts` `app/src/renderer/app.ts`<br>`app/test/writing-discovery.test.ts` `app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_panes.py` checks both readers, divider geometry and Toggle Task in Read. | works |
| TAB-34 | Scroll overflowing top tabs by the dominant wheel axis at 28 px per line or one strip width per page. Ignore Control-wheel. | `app/src/renderer/tab-bar.ts`<br>`app/test/r2-chrome.test.ts` | By hand<br>Blood: Dominant axis and Control-wheel need event checks. | missing |
| TAB-35 | Keep pinned labels stationary while ordinary tabs scroll. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/r2-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-36 | Separate pinned and scrolling labels by at least 12 px. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/r2-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-37 | Keep horizontal pins 62 px wide. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/tab-design.test.ts` `app/test/r2-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-38 | Reset Zen on relaunch. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/tab-design.test.ts` `app/test/r2-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-39 | Show Edited next to the active file in split headers. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/tab-design.test.ts` `app/test/r2-chrome.test.ts` | By hand<br>Blood: Split state and compact pin labels need visual or accessibility checks. | missing |
| TAB-40 | Invoke New with Command+N. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| TAB-41 | Invoke Close Tab with Command+W. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/pkg/page/READER.md` | works |
| TAB-42 | Invoke Zen Mode with Command+Shift+J. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/pkg/page/READER.md` | works |
| TAB-43 | Invoke Close Pinned Tab from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-44 | Invoke Next Tab with Command+Shift+]. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-45 | Invoke Previous Tab with Command+Shift+[. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-46 | Invoke Pin Tab from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-47 | Invoke Open with Command+O. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-48 | Invoke New Tab with Command+T. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/pkg/page/READER.md` | works |
| TAB-49 | Invoke Quit with Command+Q. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-50 | Invoke Cut with Command+X. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-51 | Invoke Copy with Command+C. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-52 | Invoke Paste with Command+V. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-53 | Invoke Select All with Command+A. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-54 | Invoke About SimpleMD from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Needs foreground macOS window actions. | missing |
| TAB-55 | Invoke Hide SimpleMD with Command+H. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Needs foreground macOS window actions. | missing |
| TAB-56 | Invoke Hide Others with Command+Option+H. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Needs foreground macOS window actions. | missing |
| TAB-57 | Invoke Show All from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Needs foreground macOS window actions. | missing |
| TAB-58 | Invoke Full Screen with Control+Command+F. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Needs foreground macOS window actions. | missing |
| TAB-59 | Invoke Developer Tools with Option+Command+I in development builds only. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: The native app has no Electron developer tools. | missing |
| TAB-60 | Invoke Minimize with Command+M. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Needs foreground macOS window actions. | missing |
| TAB-61 | Invoke Zoom Window from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Needs foreground macOS window actions. | missing |
| TAB-62 | Invoke Bring All to Front from the native menu. | `app/src/main/menu.ts` `app/src/shared/commands.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Needs foreground macOS window actions. | missing |
| TAB-63 | Active titles, duplicate tab names, middle truncation and split file names stay visible. | `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/app-chrome.test.ts` | By hand<br>Blood: Split state and compact pin labels need visual or accessibility checks. | missing |
| TAB-64 | A typed key rewrites nothing in the window title or the tab bar. | `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/app-chrome.test.ts` | Keep typing, opening and resizing responsive. | not applicable: old internals |
| TAB-65 | Group close protects pins, respects strip order and stops on cancellation. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand<br>Blood: Close cancellation, discarded edits or targeted context actions remain open. | missing |
| TAB-66 | Argv opens mixed paths and local URLs in order, decoding file URLs once. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand<br>Blood: Open policy and aliases need file handling work. | missing |
| TAB-67 | Native file requests preserve pre-ready events and events arriving during drain. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand<br>Blood: Open policy and aliases need file handling work. | missing |
| TAB-68 | Failed native open does not prevent subsequent files from opening. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand<br>Blood: Open policy and aliases need file handling work. | missing |
| TAB-69 | CLI batch protocol validates each location, creation flag and request size. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand<br>Blood: Requires CLI relay or draft and save work. | missing |
| TAB-70 | CLI missing-file drafts write nothing, save to their bound path and reject an intervening file. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand<br>Blood: Requires CLI relay or draft and save work. | missing |
| TAB-71 | A CLI batch completes once after the final distinct tab closes, including duplicate targets. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand<br>Blood: Requires CLI relay or draft and save work. | missing |
| TAB-72 | A batch closed during acceptance still sends exactly one final close. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand<br>Blood: Requires CLI relay or draft and save work. | missing |
| TAB-73 | A bound draft can replace its destination only after an explicit Save As confirmation. | `app/src/shared/closed-tabs.ts` `app/src/main/open-requests.ts` `app/src/main/cli-protocol.ts` `app/src/renderer/app.ts`<br>`app/test/file-tabs.test.ts` | By hand<br>Blood: Requires CLI relay or draft and save work. | missing |
| TAB-74 | Keep editor state attached to the tab when a file moves. | `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/files-tabs-dom.test.ts` | By hand<br>Blood: Needs file moves, reload or launch-state checks. | missing |
| TAB-75 | The renderer has the saved settings before a prepared document can reach it. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand<br>Blood: Needs file moves, reload or launch-state checks. | missing |
| TAB-76 | The launch document is read and sent to the worker before the app waits to become ready. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | Keep typing, opening and resizing responsive. | not applicable: old internals |
| TAB-77 | Pinned files load beside the launch and never open ahead of the requested document. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand<br>Blood: Launch restore does not load missing and slow pins independently. | missing |
| TAB-78 | The editor module is preloaded after the first readable paint, never at boot. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | Keep typing, opening and resizing responsive. | not applicable: old internals |
| TAB-79 | Show a requested launch document even on a login launch. | `app/src/main/main.ts`<br>`app/test/launch-order.test.ts` | By hand<br>Blood: Open policy and aliases need file handling work. | missing |
| TAB-80 | Exclude the test driver from installed startup code. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | Keep debug controls out of releases. | not applicable: old internals |
| TAB-81 | Main owns the flush while wake is pending or its payload has not mounted. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | Keep pending text safe on close. | not applicable: old internals |
| TAB-82 | Closing a dormant pin uses its main-process buffer. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | Keep pending text safe on close. | not applicable: old internals |
| TAB-83 | Close or quit cleanly with an invalid UTF-8 buffer whose decoded text exceeds the edit limit. | `app/src/main/main.ts` `app/src/main/document-session.ts`<br>`app/test/launch-order.test.ts` | By hand<br>Blood: Close cancellation, discarded edits or targeted context actions remain open. | missing |
| TAB-84 | A watched rewrite above the edit limit is adopted in main and can settle. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | By hand<br>Blood: Needs file moves, reload or launch-state checks. | missing |
| TAB-85 | Closing a pin while Wake waits for stat never queues a render after release. | `app/src/main/document-session.ts` `app/src/main/document-deadline.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/launch-order.test.ts` | Keep typing, opening and resizing responsive. | not applicable: old internals |
| TAB-86 | Bounds, zoom and document typography do not rebuild native menus. | `app/src/main/menu-state.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | Keep typing, opening and resizing responsive. | not applicable: old internals |
| TAB-87 | Git action follows the document path and stays available after a failed read. | `app/src/main/menu-state.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Git and system menu refresh need native checks. | missing |
| TAB-88 | Recents rebuild app and OS menus while pane mode only rebuilds the app menu. | `app/src/main/menu-state.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Git and system menu refresh need native checks. | missing |
| TAB-89 | Update the View menu when tab placement or collapse changes. | `app/src/main/menu-state.ts` `app/src/renderer/app.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: Git and system menu refresh need native checks. | missing |
| TAB-90 | Finder opens a real file separately from its CLI draft. | `app/src/main/open-path.ts` `app/src/renderer/app.ts`<br>`app/test/open-path.test.ts` | By hand<br>Blood: Open policy and aliases need file handling work. | missing |
| TAB-91 | Use Source for editor jobs and line targets. | `app/src/shared/open-policy.ts` `app/src/renderer/app.ts`<br>`app/test/open-policy.test.ts` | By hand<br>Blood: `blood/app/proof/cli.py` checks Source for COMMIT_EDITMSG and line targets. | works |
| TAB-92 | A file that is not text is refused by its extension. | `app/src/shared/open-policy.ts` `app/src/renderer/app.ts`<br>`app/test/open-policy.test.ts` | By hand<br>Blood: Open policy and aliases need file handling work. | missing |
| TAB-93 | A slow pin holds up neither the launch document nor the other pins, and order follows the pin list. | `app/src/main/pin-restore.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pin-restore.test.ts` | By hand<br>Blood: Launch restore does not load missing and slow pins independently. | missing |
| TAB-94 | A missing or unreadable pin is skipped and never rejects the launch. | `app/src/main/pin-restore.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pin-restore.test.ts` | By hand<br>Blood: Launch restore does not load missing and slow pins independently. | missing |
| TAB-95 | A launch with no document shows the last pin itself and leaves the others for the tab strip. | `app/src/main/pin-restore.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pin-restore.test.ts` | By hand<br>Blood: Launch restore does not load missing and slow pins independently. | missing |
| TAB-96 | A restored tab joins the strip without taking the pane from the document on screen. | `app/src/main/pin-restore.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pin-restore.test.ts` | By hand<br>Blood: Launch restore does not load missing and slow pins independently. | missing |
| TAB-97 | Pins persist as app state and restore only existing files in order. | `app/src/main/pinned-tabs.ts` `app/src/main/settings-store.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pinned-tabs.test.ts` | By hand<br>Blood: Launch restore does not load missing and slow pins independently. | missing |
| TAB-98 | Pins stay first, reorder within sections, unpin, and retain active panes. | `app/src/main/pinned-tabs.ts` `app/src/main/settings-store.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pinned-tabs.test.ts` | By hand<br>Blood: Pinned order, last-pin behavior and alias identity need separate checks. | missing |
| TAB-99 | Normal close leaves a pin, switches away and never removes the last pin. | `app/src/main/pinned-tabs.ts` `app/src/main/settings-store.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pinned-tabs.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` leaves a pin for the next tab and keeps the last pin. | works |
| TAB-100 | Pinned rows and commands use file identity and pin-first keyboard order. | `app/src/main/pinned-tabs.ts` `app/src/main/settings-store.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/pinned-tabs.test.ts` | By hand<br>Blood: Pinned order, last-pin behavior and alias identity need separate checks. | missing |
| TAB-101 | Keep the selected ordinary tab visible when the strip overflows. | `app/src/renderer/tab-bar.ts` `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/r2-chrome.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-102 | Edited stays visible in top tabs, sidebar and revealed zen at narrow widths. | `app/src/renderer/tab-bar.ts` `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/r2-chrome.test.ts` | By hand<br>Blood: Split state and compact pin labels need visual or accessibility checks. | missing |
| TAB-103 | A prepared launch document opens with the saved settings, a restored pin renders only when shown, and panes share one KaTeX stylesheet. | `app/src/main/markdown.ts` `app/src/renderer/app.ts`<br>`app/test/startup-dom.test.ts` | By hand<br>Blood: Needs file moves, reload or launch-state checks. | missing |
| TAB-104 | Keep compact tabs legible when Zen controls appear. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts`<br>`app/test/tab-design.test.ts` | By hand<br>Blood: Zen reveal timing, focus and compact labels remain open. | missing |
| TAB-105 | Duplicate names include enough parent folders to identify the file. | `app/src/shared/tab-labels.ts` `app/src/renderer/app.ts`<br>`app/test/tab-labels.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-106 | Narrow tabs keep the file ending and ellipsize the start. | `app/src/shared/tab-labels.ts` `app/src/renderer/app.ts`<br>`app/test/tab-labels.test.ts` | By hand<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-107 | Pinned fragments distinguish shared initials, prefixes, case and duplicate names. | `app/src/shared/tab-labels.ts` `app/src/renderer/app.ts`<br>`app/test/tab-labels.test.ts` | By hand<br>Blood: Split state and compact pin labels need visual or accessibility checks. | missing |
| TAB-108 | Recent files with one name show the folder that differs. | `app/src/shared/tab-labels.ts` `app/src/renderer/app.ts`<br>`app/test/tab-labels.test.ts` | By hand<br>Blood: `blood/app/tabs_tests.blood` | works |
| TAB-109 | Opening and activating tabs retains order and focuses an existing view. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand<br>Blood: `blood/app/proof/routes.py` checks order, surviving paths and pin protection. The horizontal strip offers Close Tabs to the Right. | works |
| TAB-110 | Two panes never show one document twice and tab selection focuses its pane. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand<br>Blood: The borrowed reader lacks independent tab ownership. | missing |
| TAB-111 | Closing uses a dormant tab, then collapses the pane, then empties the window. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand<br>Blood: Close cancellation, discarded edits or targeted context actions remain open. | missing |
| TAB-112 | In-place navigation preserves the pane identity and tab position. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand<br>Blood: Needs file moves, reload or launch-state checks. | missing |
| TAB-113 | Last active tab toggles across panes and drops closed or replaced tabs. | `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-layout.test.ts` | By hand<br>Blood: The borrowed reader lacks independent tab ownership. | missing |
| TAB-114 | Rows retain order, duplicate folders, dirty state and split pane position. | `app/src/shared/tab-presentation.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-presentation.test.ts` | By hand<br>Blood: The native strip has no vertical sidebar. | missing |
| TAB-115 | Tab navigation follows orientation, wraps, and handles boundaries. | `app/src/shared/tab-presentation.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-presentation.test.ts` | By hand<br>Blood: `blood/app/proof/tab_keys.py` verifies top tabs. Sidebar keys remain open. | missing |
| TAB-116 | View toggle shows a sidebar from top tabs and persists collapse separately. | `app/src/shared/tab-presentation.ts` `app/src/shared/tab-layout.ts` `app/src/renderer/app.ts`<br>`app/test/tab-presentation.test.ts` | By hand<br>Blood: The native strip has no vertical sidebar. | missing |
| TAB-117 | Sidebar navigation, resize, collapse and live placement preserve the open document. | `app/src/renderer/tab-bar.ts` `app/src/renderer/app.ts` `app/src/renderer/style.css`<br>`app/test/tab-sidebar.test.ts` | By hand<br>Blood: The native strip has no vertical sidebar. | missing |
| TAB-118 | Clamp document split ratios to 20 through 80 percent. | `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand<br>Blood: `blood/app/proof/tab_panes.py` checks both readers, divider geometry and Toggle Task in Read. | works |
| TAB-119 | Save separate horizontal and vertical ratios. | `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand<br>Blood: Reader panes only split left and right. | missing |
| TAB-120 | Reset the document divider to 50 percent on double-click. | `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand<br>Blood: `blood/app/proof/tab_panes.py` checks both readers, divider geometry and Toggle Task in Read. | works |
| TAB-121 | Avoid rebuilding the View menu on sidebar width changes. | `app/src/main/menu-state.ts`<br>`app/test/menu-state.test.ts` | Keep typing, opening and resizing responsive. | not applicable: old internals |
| TAB-122 | Middle-click a tab to request ordinary close without activating it first. Keep the usual pin protection. | `app/src/renderer/tab-bar.ts` | Interaction test<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-123 | Use Command+1 through Command+8 for tab positions and Command+9 for the last tab. | `app/src/renderer/app.ts` | Interaction test<br>Blood: `blood/app/proof/tab_daily.py` checks the native strip, menu actions, actual shortcut dispatch and the private clipboard. | works |
| TAB-124 | Keep window shortcuts out of IME composition. Recognize shifted bracket keys and Option-modified letters by physical key. | `app/src/renderer/app.ts` `app/src/renderer/window-keymap.ts` | Interaction test<br>Blood: Physical layouts and composition need a keyboard check. | missing |
| TAB-125 | Show enabled, visible commands with menu labels and Mac key hints. Exclude native roles and restrict table operations to an editor table. | `app/src/renderer/pane.ts` `app/src/main/main.ts` `app/src/shared/commands.ts` | Interaction test<br>Blood: Palette filtering, hints, focus and path search need wider checks. | missing |
| TAB-126 | Put open tabs first in the palette and current banner buttons immediately after them with a "This file" hint. | `app/src/renderer/pane.ts` `app/src/main/main.ts` `app/src/shared/commands.ts` | Interaction test<br>Blood: Palette filtering, hints, focus and path search need wider checks. | missing |
| TAB-127 | Search recent paths and headings alongside commands. Jump to the selected heading in the editor or reader. | `app/src/renderer/pane.ts` `app/src/main/main.ts` `app/src/shared/commands.ts` | Interaction test<br>Blood: Palette filtering, hints, focus and path search need wider checks. | missing |
| TAB-128 | Offer Close Other Tabs and Close Tabs Below in the sidebar or Close Tabs to the Right across the top. | `app/src/renderer/pane.ts` `app/src/main/main.ts` `app/src/shared/commands.ts` | Interaction test<br>Blood: `blood/app/proof/routes.py` checks order, surviving paths and pin protection. The horizontal strip offers Close Tabs to the Right. | works |
| TAB-129 | Use the right-clicked tab for path, duplicate, move, bulk close, pin, close, detach and reveal actions. Disable path-dependent actions on untitled tabs. | `app/src/main/main.ts` | Native interaction test<br>Blood: Close cancellation, discarded edits or targeted context actions remain open. | missing |
| TAB-130 | Offer Retry when a sleeping tab fails to reopen. | `app/src/renderer/app.ts` | Interaction test<br>Blood: Needs file moves, reload or launch-state checks. | missing |
| TAB-131 | Show the Zen exit shortcut for four seconds. Reveal controls on keyboard focus and let open panels handle Escape first. | `app/src/renderer/window-chrome.ts` | Interaction test<br>Blood: Zen reveal timing, focus and compact labels remain open. | missing |
| TAB-132 | Store only paths for Reopen Closed Tab. Never restore discarded edits or editor snapshots. | `app/src/shared/closed-tabs.ts` | Interaction test<br>Blood: Close cancellation, discarded edits or targeted context actions remain open. | missing |
| TAB-133 | Use the Layout menu to toggle the sidebar or choose a split direction. Dismiss it with Escape or an outside click. | `app/src/renderer/window-chrome.ts` `app/src/renderer/index.html` `app/src/renderer/pane.ts` | Interaction test<br>Blood: Reader panes only split left and right. | missing |
| TAB-134 | Switch Show Tab Sidebar to Hide Tab Sidebar while visible. Hide folder commands when folder browsing is off and disable them without a path. | `app/src/main/menu.ts` | Interaction test<br>Blood: The native strip has no vertical sidebar. | missing |
| TAB-135 | Expose selected state, pin, unsaved changes and pane position to assistive technology. Delete requests close on a focused tab in either orientation. | `app/src/renderer/tab-bar.ts` `app/src/shared/tab-presentation.ts` | Keyboard and accessibility test<br>Blood: Split state and compact pin labels need visual or accessibility checks. | missing |
| TAB-136 | Use Left and Right across the top or Up and Down in the sidebar, wrapping at each end. Home and End jump to extremes. Enter and Space activate. | `app/src/renderer/tab-bar.ts` `app/src/shared/tab-presentation.ts` | Keyboard and accessibility test<br>Blood: `blood/app/proof/tab_keys.py` verifies top tabs. Sidebar keys remain open. | missing |
| TAB-137 | Restore up to 100 distinct absolute pinned paths without NUL characters. | `app/src/main/settings-store.ts` | Disposable profile test<br>Blood: `blood/app/proof/pin_paths.py` checks 100 distinct absolute paths through Open Quickly. | works |
| TAB-138 | Use Command+Shift+P for the palette. Move with Up and Down or Control+P and Control+N. Enter runs the selection and Escape restores focus. | `app/src/renderer/ui.ts` `app/src/renderer/pane.ts` | Keyboard and accessibility test<br>Blood: Palette filtering, hints, focus and path search need wider checks. | missing |
| TAB-139 | Use Command+Backslash for left and right panes, Command+Shift+Backslash for top and bottom and Control+Command+S for the tab sidebar. | `app/src/shared/commands.ts` `app/src/main/menu.ts` | Interaction test<br>Blood: Reader panes only split left and right. | missing |
| TAB-140 | Mark the drop side from the target midpoint on the strip axis. Drag a saved tab into or out of the pinned group to change pin state. | `app/src/renderer/tab-bar.ts` `app/src/main/main.ts` | Interaction test<br>Blood: Drag cancellation and pin transitions are absent. | missing |
| TAB-141 | Let Command+N and the visible New Tab command create the same new document. Hide the separate New item in File and the palette. | `app/src/main/menu.ts` `app/src/renderer/pane.ts` | Native menu test<br>Blood: Command+N still creates a window. | missing |

## Themes, fonts, settings and config file

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| CFG-01 | Use $XDG_CONFIG_HOME/simplemd/config or ~/.config/simplemd/config on Mac. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/profile_files.py` checks isolated profiles. XDG lookup remains open. | partly |
| CFG-02 | later: other platform. Use %APPDATA%\\SimpleMD\\config on Windows. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: Other platform | does not apply |
| CFG-03 | Use $SMD_USER_DATA/config for an isolated profile. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/profile_files.py` checks isolated SIMPLEMD_BLOOD_HOME profiles, startup, Vim motion, unchanged FIFO and oversized files, and session-only Zen. | works |
| CFG-04 | Parse one key = value per line. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-05 | Treat # outside double quotes as a comment. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-06 | Decode JSON escapes in quoted strings. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-07 | Accept yes, no, on and off as boolean aliases. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-08 | Ignore case in choices. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-09 | Use the last valid duplicate. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-10 | Show invalid lines with line numbers. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` | works |
| CFG-11 | Update every occurrence of a changed key. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-12 | Retain unknown lines, order, comments and line endings. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-13 | Apply defaults on deletion and report the missing file. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` removes the profile directory while two editors are open, checks the missing notice and default size, then recreates it and checks the new size after polling. | works |
| CFG-14 | Poll during watch failure and retry the watch every 2 seconds. | `app/src/main/config-store.ts` `app/src/shared/config.ts` `app/src/shared/config-schema.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/watch_profile.py` | works |
| CFG-15 | Apply changes to open windows immediately. | `app/src/renderer/settings.ts` `app/src/renderer/document-style.ts` `app/src/shared/types.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` | works |
| CFG-16 | Use 16 px system type with line height 1.5 and maximum width 980 px in GitHub style. | `app/src/renderer/style.css` `app/src/renderer/document-style.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Headless picture<br>Blood: `blood/pkg/page/READER.md` | works |
| CFG-17 | Disable reading typography controls in GitHub style without losing their values. | `app/src/renderer/settings.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-18 | Use the code family at 85 percent of writing size in Source and Side by side. | `app/src/renderer/style.css` `app/src/renderer/document-style.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Headless picture<br>Blood: `blood/app/config_tests.blood` checks defaults, round trips and metrics. `blood/app/proof/type_roles.py` checks the four layouts. | works |
| CFG-19 | Limit page zoom to 70 through 180 percent. | `app/src/shared/types.ts` `app/src/main/settings-store.ts`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/preferences.py` checks a 90 percent stop. Native zoom steps and limits differ. | partly |
| CFG-20 | Use the system accent for focus and mix 12 percent of it into the document selection tint. | `app/src/renderer/document-style.ts` `app/src/renderer/style.css`<br>`app/test/settings.test.ts` `app/test/themes.test.ts` `app/test/daily-driver-logic.test.ts` | Headless picture<br>Blood: `blood/app/proof/themes.py` Checks both extremes of the system selection tint. The reader focus color still comes from the theme. | partly |
| CFG-21 | Open Settings in a separate window. | `app/src/renderer/app.ts` `app/src/renderer/settings.ts`<br>`app/test/editor-preferences.js` `app/test/editor-smoke.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` | works |
| CFG-22 | Apply the selected palette to the document stage. | `app/src/renderer/app.ts` `app/src/renderer/settings.ts`<br>`app/test/editor-preferences.js` `app/test/editor-smoke.ts` | Headless picture<br>Blood: `blood/app/proof/settings.py` | works |
| CFG-23 | Remember the last Settings section. | `app/src/renderer/app.ts` `app/src/renderer/settings.ts` `app/src/shared/config-schema.ts`<br>`app/test/product-feel-dom.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings_keys.py` | works |
| CFG-24 | Normalize the image folder before saving. | `app/src/renderer/app.ts` `app/src/renderer/settings.ts` `app/src/shared/config-schema.ts`<br>`app/test/product-feel-dom.test.ts` | Disposable profile test<br>Blood: Image import uses the clipboard and file handling. | missing |
| CFG-25 | Select the light palette with `theme-light`. Default `editorial-light`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-26 | Select the dark palette with `theme-dark`. Default `editorial-dark`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-27 | Follow system colors or force light or dark with `appearance`. Default `system`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-28 | Choose Editorial or GitHub reading layout with `reading-style`. Default `editorial`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` | works |
| CFG-29 | Choose the Read typeface with `reading-font-family`. Default `Charter`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-30 | Set Read text size in pixels with `reading-font-size`. Default `19`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` | works |
| CFG-31 | Set Read line height with `reading-line-height`. Default `1.68`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-32 | Limit the reading column in characters with `content-width`. Default `58`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-33 | Show the outline rail with `outline-rail`. Default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` check the rail, depth and independent motion controls. | works |
| CFG-34 | Choose the deepest heading level on the rail with `outline-rail-levels`. Default `3`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` check the rail, depth and independent motion controls. | works |
| CFG-35 | Choose the relative destination for imported images with `image-folder`. Default `assets`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: Image import uses the clipboard and file handling. | missing |
| CFG-36 | Choose the Live Preview typeface with `writing-font-family`. Default `Charter`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks defaults, round trips and metrics. `blood/app/proof/type_roles.py` checks the four layouts. | works |
| CFG-37 | Set Live text size and scale Source text from it with `writing-font-size`. Default `19`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks defaults, round trips and metrics. `blood/app/proof/type_roles.py` checks the four layouts. | works |
| CFG-38 | Set editor line height with `writing-line-height`. Default `1.68`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks defaults, round trips and metrics. `blood/app/proof/type_roles.py` checks the four layouts. | works |
| CFG-39 | Set the writing column width in characters with `writing-content-width`. Default `58`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks defaults, round trips and metrics. `blood/app/proof/type_roles.py` checks the four layouts. | works |
| CFG-40 | Wrap Source and Side by side lines with `source-wrap`. Default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` and `blood/app/proof/type_roles.py` in Source and Side by Side | works |
| CFG-41 | Number Source and Side by side lines with `source-line-numbers`. Default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` and `blood/app/proof/type_roles.py` in Source and Side by Side | works |
| CFG-42 | Choose the face for code and Source with `code-font-family`. Default `ui-monospace`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks defaults, round trips and metrics. `blood/app/proof/type_roles.py` checks the four layouts. | works |
| CFG-43 | Set code size in pixels with `code-font-size`. Default `14`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks defaults, round trips and metrics. `blood/app/proof/type_roles.py` checks the four layouts. | works |
| CFG-44 | Set code line height with `code-line-height`. Default `1.55`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks defaults, round trips and metrics. `blood/app/proof/type_roles.py` checks the four layouts. | works |
| CFG-45 | Limit rendered code width in characters with `code-content-width`. Default `100`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks defaults, round trips and metrics. `blood/app/proof/type_roles.py` checks the four layouts. | works |
| CFG-46 | Choose automatic, A4 or Letter print size with `paper-size`. Default `auto`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks paper choices and malformed settings with line numbers and expected values. | works |
| CFG-47 | Choose the editor entered from Read with `mode`. Default `live`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` verifies the three modes. The native default is Source. | partly |
| CFG-48 | Choose the initial Open Quickly search scope with `open-quickly-scope`. Default `repo`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/project-links` checks both search scopes and native window versus tab counts. | works |
| CFG-49 | Open files in tabs or windows with `open-in`. Default `tab`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/project-links` checks both search scopes and native window versus tab counts. | works |
| CFG-50 | Put tabs across the top or in a sidebar with `tab-style`. Default `top`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: Native tabs and folder panel lack these sidebar preferences. | missing |
| CFG-51 | Set sidebar width in pixels with `sidebar-width`. Default `180`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: Native tabs and folder panel lack these sidebar preferences. | missing |
| CFG-52 | Hide the tab sidebar with `sidebar-collapsed`. Default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: Native tabs and folder panel lack these sidebar preferences. | missing |
| CFG-53 | Offer sibling Markdown files with `folder-files`. Default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-54 | Collapse the folder list with `folder-files-collapsed`. Default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: Native tabs and folder panel lack these sidebar preferences. | missing |
| CFG-55 | Animate window controls with `ui-motion`. Default `subtle`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/outline_tests.blood` and `blood/app/proof/outline_levels.py` check the rail, depth and independent motion controls. | works |
| CFG-56 | Automatically save eligible edits with `autosave`. Default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/preferences.py` verifies autosave off. `blood/app/proof/config-files.py` checks the default idle save. | works |
| CFG-57 | Use Vim bindings in the editor with `vim`. Default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/profile_files.py` checks isolated SIMPLEMD_BLOOD_HOME profiles, startup, Vim motion, unchanged FIFO and oversized files, and session-only Zen. | works |
| CFG-58 | Check spelling in prose with `spellcheck`. Default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` | works |
| CFG-59 | Load remote images with `remote-images`. Default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: The native reader stays offline by design. | missing |
| CFG-60 | Check for updates automatically with `auto-update`. Default `true`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: No updater or login registration in this build. | missing |
| CFG-61 | Start the app at login with `launch-at-login`. Default `false`. | `app/src/shared/config-schema.ts` `app/src/shared/config.ts`<br>`app/test/config.test.ts` `app/test/settings.test.ts` | Disposable profile test<br>Blood: No updater or login registration in this build. | missing |
| CFG-62 | Tab settings round trip and sidebar width clamps at every config boundary. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: Native tabs and folder panel lack these sidebar preferences. | missing |
| CFG-63 | Config preserves comments, unknown lines, order, quotes and CRLF. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` | works |
| CFG-64 | Report an invalid value with its line number. Keep the last valid occurrence or use the default if none was valid. | `app/src/shared/config.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-65 | Explain malformed config lines and show the expected value type. | `app/src/shared/config.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks paper choices and malformed settings with line numbers and expected values. | works |
| CFG-66 | later: other platform. Use the Windows roaming application data folder outside isolated profiles. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: Other platform | does not apply |
| CFG-67 | Merge the latest disk config before applying a Settings change. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` | works |
| CFG-68 | Avoid polling while the config watch is healthy. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/watch_profile.py` | works |
| CFG-69 | An edit made between the first read and the start of the watch is not lost. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/watch_profile.py` Tests a live atomic replacement. No forced edit during watch setup. | partly |
| CFG-70 | A symlinked config is followed to its target. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-71 | Recover after the config folder disappears and returns. Poll during watch outages. | `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` removes the profile directory while two editors are open, checks the missing notice and default size, then recreates it and checks the new size after polling. | works |
| CFG-72 | Retain unrelated invalid config lines when changing a setting. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-73 | Legacy font and width migrate only when explicitly stored. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-74 | Config writes preserve symlinks and update their real targets. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-75 | Old typography values migrate once without changing other bytes or replacing a symlink. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-76 | A fresh config uses its initial settings and never migrates later edits. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-77 | A config kept without its profile is never migrated. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-78 | An interrupted config replacement retries only while the original is untouched. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-79 | Typography migration leaves the config intact after a migration failure. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-80 | Reject config files at or above 1,000,000 bytes. | `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/profile_files.py` checks isolated SIMPLEMD_BLOOD_HOME profiles, startup, Vim motion, unchanged FIFO and oversized files, and session-only Zen. | works |
| CFG-81 | Config rejects FIFO reads without blocking startup. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/profile_files.py` checks isolated SIMPLEMD_BLOOD_HOME profiles, startup, Vim motion, unchanged FIFO and oversized files, and session-only Zen. | works |
| CFG-82 | Zen is session-only and old config cannot restore it. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/profile_files.py` checks isolated SIMPLEMD_BLOOD_HOME profiles, startup, Vim motion, unchanged FIFO and oversized files, and session-only Zen. | works |
| CFG-83 | Config changes apply and the directory watch recovers after a runtime or startup failure. | `app/src/shared/config.ts` `app/src/shared/config-schema.ts` `app/src/main/config-store.ts`<br>`app/test/config.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/watch_profile.py` | works |
| CFG-84 | Read and Live share extraction of inline and display math. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Fixture test<br>Blood: `blood/pkg/markdown/extras_tests.blood` | partly |
| CFG-85 | Math rejects escaped dollars, word interiors, blank display lines and trailing prose. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Fixture test<br>Blood: `blood/pkg/markdown/extras_tests.blood` | partly |
| CFG-86 | Paper size follows region with explicit overrides and one schema key. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-87 | Font choices exclude symbol, emoji and braille families without excluding text fonts. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/installed_fonts.py` checks the native list, generic families, exclusions and missing configured family. | works |
| CFG-88 | Picker paths are repo relative or home abbreviated with correct highlight positions. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Fixture test<br>Blood: Needs picker path and fragment checks. | missing |
| CFG-89 | Link locations retain decoded heading fragments for new tabs. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Fixture test<br>Blood: Needs picker path and fragment checks. | missing |
| CFG-90 | GitHub dollar-backtick math preserves TeX escaped dollars. | `app/src/shared/github-math.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/themes.ts` `app/src/shared/config-schema.ts`<br>`app/test/daily-driver-logic.test.ts` | Fixture test<br>Blood: Needs shared math and Live Preview cases. | missing |
| CFG-91 | Failed login changes still apply this and later config edits without throwing. | `app/src/main/settings-apply.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings-apply.test.ts` | Disposable profile test<br>Blood: No updater or login registration in this build. | missing |
| CFG-92 | Settings reports write failures to UI callers without throwing. | `app/src/main/settings-apply.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings-apply.test.ts` | Disposable profile test<br>Blood: Needs a failed config write. | missing |
| CFG-93 | Login is opt-in for missing, corrupt and non-boolean settings. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: No updater or login registration in this build. | missing |
| CFG-94 | Untrusted settings cannot inject invalid bounds. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-95 | Pending settings survive immediate quit when flushed. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings.py` checks disk changes surviving a patch and `blood/app/proof/preferences.py` checks restart after quit. | works |
| CFG-96 | A fresh install does not create migrated settings. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-97 | Migration copies settings and recents, leaves caches and the old profile untouched, and is idempotent. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-98 | Existing new settings and recents win over the old profile. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-99 | An existing new cache does not prevent settings migration. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-100 | An unreadable old settings path does not prevent startup or leave new settings. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-101 | Permission-denied old settings leave the old file intact. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-102 | SMD_USER_DATA isolation skips migration even with an old profile. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-103 | Remote images default on and persist an explicit boolean preference. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: The native reader stays offline by design. | missing |
| CFG-104 | Obsolete preview settings load, patch and save without retaining their keys. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-105 | Settings offers the built-in fonts at once and the installed ones when the system has listed them. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/installed_fonts.py` checks local choices. Timing, locale order and failure notices remain open. | partly |
| CFG-106 | No Settings reply waits for the font listing. | `app/src/renderer/settings.ts` `app/src/main/settings.ts` `app/src/main/settings-store.ts` `app/src/shared/config-schema.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/installed_fonts.py` checks local choices. Timing, locale order and failure notices remain open. | partly |
| CFG-107 | Ignore settings files at or above 1,000,000 bytes and skip migration of those files. | `app/src/main/settings-store.ts` `app/src/main/profile-read.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/profile_files.py` Rejects a config of one million bytes. No legacy migration. | partly |
| CFG-108 | In each theme, body, links, quotes, code, tables, selection and syntax meet AA. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Contrast measurement<br>Blood: `blood/app/proof/themes.py` compares all eight generated palettes and contrast ratios. `blood/app/config_tests.blood` checks the selectable names. | works |
| CFG-109 | Theme schema choices all name token files with the right appearance. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Disposable profile test<br>Blood: `blood/app/proof/themes.py` compares all eight generated palettes and contrast ratios. `blood/app/config_tests.blood` checks the selectable names. | works |
| CFG-110 | Shiki emits semantic theme tokens, so changing palettes requires no parse or highlight. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Theme switch test<br>Blood: Native syntax colors need a palette change proof. | missing |
| CFG-111 | In each theme, tabs, toolbar and other chrome on the sheet meet AA. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Contrast measurement<br>Blood: `blood/app/proof/themes.py` All eight palettes pass on page, code, table, button, selection, alert and search fills. Native control states remain unchecked. | partly |
| CFG-112 | Quick Look shows the default themes, with text and links at AA on page and code surfaces. | `app/src/shared/themes.ts` `app/src/shared/config-schema.ts` `app/src/main/markdown.ts`<br>`app/test/themes.test.ts` | Contrast measurement<br>Blood: Needs native contrast and selection measurements. | missing |
| CFG-113 | Closed windows release their theme listeners while other windows still update. | `app/src/main/window-theme.ts` `app/src/shared/config-schema.ts`<br>`app/test/window-theme.test.ts` | Keep open windows in sync. | not applicable: old internals |
| CFG-114 | Change zoom in steps of 20 percentage points. | `app/src/main/main.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/preferences.py` checks a 90 percent stop. Native zoom steps and limits differ. | partly |
| CFG-115 | Reset zoom to 100 percent. | `app/src/main/main.ts`<br>`app/test/menu-state.test.ts` | By hand<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-116 | Set the reading font to System or Charter in the palette. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-117 | Set the reading width to Narrow, Normal or Wide in the palette at 48, 58 or 100 characters respectively. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/app/proof/preferences.py` checks both readers, preset changes, GitHub overrides, reset, folder visibility and the symlink and target bytes after restart. | works |
| CFG-118 | Change reading size by 2 px in the toolbar within 10 to 40 px. GitHub style shows a fixed 16 px. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/pkg/page/READER.md` | works |
| CFG-119 | Close reading options with Escape or an outside click and refocus the summary. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/app/proof/settings_keys.py` Escape returns from the native Settings window. No outside click test. | partly |
| CFG-120 | Offer Editorial Light, GitHub Light, Solarized Light and High Contrast Light with color swatches. | `app/src/shared/themes.ts` `app/src/renderer/document-style.ts` `app/src/renderer/settings.ts` | Headless picture<br>Blood: `blood/app/proof/settings_keys.py` | works |
| CFG-121 | Offer Editorial Dark, GitHub Dark, Solarized Dark and High Contrast Dark with color swatches. | `app/src/shared/themes.ts` `app/src/renderer/document-style.ts` `app/src/renderer/settings.ts` | Headless picture<br>Blood: `blood/app/proof/settings_keys.py` | works |
| CFG-122 | Remember separate light and dark palettes. Follow system appearance in System and hold the chosen appearance in Light or Dark. | `app/src/main/main.ts` `app/src/renderer/settings.ts` `app/src/renderer/document-style.ts` `app/src/renderer/style.css` | Interaction test<br>Blood: `blood/app/proof/profile_read.py` checks both editor palettes across system changes and explicit overrides. | works |
| CFG-123 | Outline the selected tab and active toolbar button in High Contrast Light and High Contrast Dark. | `app/src/renderer/document-style.ts` `app/src/renderer/style.css` | Headless picture<br>Blood: Needs native contrast and selection measurements. | missing |
| CFG-124 | Fall back to Iowan Old Style, Sitka Text, Constantia, Noto Serif, Liberation Serif, Georgia and serif for reading and the same writing family. | `app/src/renderer/document-style.ts` `app/src/renderer/style.css` | Headless picture<br>Blood: Needs missing font fallback checks. | missing |
| CFG-125 | Use system-ui and sans-serif for a different missing writing face. Try ui-serif after New York. | `app/src/renderer/document-style.ts` `app/src/renderer/style.css` | Headless picture<br>Blood: Needs missing font fallback checks. | missing |
| CFG-126 | Fall back to SF Mono, Cascadia Mono, Menlo, Consolas and monospace for code. | `app/src/renderer/document-style.ts` `app/src/renderer/style.css` | Headless picture<br>Blood: Needs missing font fallback checks. | missing |
| CFG-127 | Use writing line height in Source and Side by side. Allow 1.4 times the writing width in monospace characters plus 48 px of padding. | `app/src/renderer/document-style.ts` `app/src/renderer/style.css` | Headless picture<br>Blood: `blood/app/proof/type_roles.py` checks layout and pitch. Exact glyph and gutter drawing remain open. | partly |
| CFG-128 | Use the Code size, line height and width for rendered blocks and turn off code ligatures. | `app/src/renderer/document-style.ts` `app/src/renderer/style.css` | Headless picture<br>Blood: `blood/app/proof/type_roles.py` checks layout and pitch. Exact glyph and gutter drawing remain open. | partly |
| CFG-129 | Use the code face for inline code and fenced or indented code in Live Preview. | `app/src/renderer/live.ts` `app/src/renderer/style.css` | Headless picture<br>Blood: `blood/app/proof/type_roles.py` checks layout and pitch. Exact glyph and gutter drawing remain open. | partly |
| CFG-130 | Offer system-ui, ui-serif, serif, sans-serif, ui-monospace and New York on Mac. Keep the configured family selectable even if absent. | `app/src/main/system-fonts.ts` `app/src/renderer/settings.ts` | Disposable profile test<br>Blood: `blood/app/proof/installed_fonts.py` checks the native list, generic families, exclusions and missing configured family. | works |
| CFG-131 | Sort installed text families in locale order. Retain system choices and show a notice on failure, a 15 second timeout or output over 16 MiB. | `app/src/main/system-fonts.ts` `app/src/renderer/settings.ts` | Disposable profile test<br>Blood: `blood/app/proof/installed_fonts.py` checks local choices. Timing, locale order and failure notices remain open. | partly |
| CFG-132 | Cycle General, Appearance, Text and Editing with Left and Right. Home and End select the first and last sections. Keep errors visible while scrolling. | `app/src/renderer/settings.ts` | Keyboard and accessibility test<br>Blood: `blood/app/proof/settings_keys.py` Arrow keys, Home and End cycle the sections. A long error can scroll away. | partly |
| CFG-133 | Use steps of 1 for sizes, widths and outline depth and 0.05 for line heights. Accept in-range fractional config numbers except integer heading depth and rounded sidebar width. | `app/src/shared/config-schema.ts` `app/src/renderer/settings.ts` | Disposable profile test<br>Blood: `blood/app/proof/settings_keys.py` Checks size, width and line height steps. Width and size round to integers. Depth has no stepper. | partly |
| CFG-134 | Keep zoom, window bounds, recent files, pins and dismissal of the default app offer across launches, separate from user config. | `app/src/main/settings-store.ts` `app/src/shared/types.ts` | Disposable profile test<br>Blood: `blood/app/proof/window_state.py` Checks saved zoom, geometry and section isolation. No default-app dismissal. | partly |
| CFG-135 | Start Settings at 540 by 720 with a 440 by 480 minimum. | `app/src/main/settings-window.ts` | Native interaction test<br>Blood: `blood/app/proof/settings.py` and `blood/app/proof/profile_read.py` open Settings by shortcut and switch appearance. Window persistence and reuse remain open. | partly |
| CFG-136 | Accept saved window sizes from 420 by 320 through 20,000 by 20,000. | `app/src/main/settings-store.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-137 | Show the config path with Open Config File and Reveal. Report open or registration failure and refresh default app status after a request. | `app/src/renderer/settings.ts` `app/src/main/settings-window.ts` | Native interaction test<br>Blood: `blood/app/proof/settings_keys.py` Invokes both config actions on a private board. No external launch or registration. | partly |
| CFG-138 | Reuse and refocus one Settings window. Disable minimize, maximize and full screen. Explain how to reopen it on load failure. | `app/src/renderer/settings.ts` `app/src/main/settings-window.ts` | Native interaction test<br>Blood: `blood/app/proof/settings.py` and `blood/app/proof/profile_read.py` open Settings by shortcut and switch appearance. Window persistence and reuse remain open. | partly |
| CFG-139 | Open Settings directly from the Aa menu. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: Needs native Settings interaction checks. | missing |
| CFG-140 | Use 1.8 em above and 0.55 em below Editorial headings and 0.9 em after prose blocks. Set H1 through H4 at 2.05, 1.55, 1.25 and 1.08 em. | `app/src/renderer/style.css` | Headless picture<br>Blood: Native typography differs. Needs layout comparisons. | missing |
| CFG-141 | Set Editorial tables at 90 percent with tabular numbers, 1.5 line height and 8 by 12 px cell padding. Italicize quotes. | `app/src/renderer/style.css` | Headless picture<br>Blood: Native typography differs. Needs layout comparisons. | missing |
| CFG-142 | In GitHub style, use 24 px above and 16 px below headings, a 1.25 line height and rules below H1 and H2. Use 16 px after prose blocks. | `app/src/renderer/style.css` | Headless picture<br>Blood: Native typography differs. Needs layout comparisons. | missing |
| CFG-143 | Scale GitHub H1 through H6 to 2, 1.5, 1.25, 1, 0.875 and 0.85 em. Mute H6 and use upright muted quotes. | `app/src/renderer/style.css` | Headless picture<br>Blood: Native typography differs. Needs layout comparisons. | missing |
| CFG-144 | Give GitHub lists 2 em of indentation and tables full-size text, bordered cells, alternating row fills and 6 by 13 px padding. | `app/src/renderer/style.css` | Headless picture<br>Blood: Native typography differs. Needs layout comparisons. | missing |
| CFG-145 | Center wrapped Source text with its line numbers at 90 percent of Source size. When wrapping is off, let long lines scroll horizontally. | `app/src/renderer/style.css` | Headless picture<br>Blood: `blood/app/proof/type_roles.py` checks layout and pitch. Exact glyph and gutter drawing remain open. | partly |
| CFG-146 | After typography migration, show once how to restore reading width 66 and writing system-ui at 17 px, line height 1.65 and width 66. | `app/src/main/main.ts` `app/src/main/config-store.ts` | Disposable profile test<br>Blood: Separate Blood profile. No Electron settings migration. | missing |
| CFG-147 | Open Settings with Command+comma. Choose System, Light or Dark from Appearance without opening Settings. | `app/src/shared/commands.ts` `app/src/main/menu.ts` | Interaction test<br>Blood: `blood/app/proof/settings.py` and `blood/app/proof/profile_read.py` open Settings by shortcut and switch appearance. Window persistence and reuse remain open. | partly |
| CFG-148 | Show the number of configuration problems and the first message with its line. Suppress repeated identical notices. | `app/src/shared/config.ts` `app/src/main/main.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` checks the count and first line. Repeated notices remain open. | partly |
| CFG-149 | Suggest appearance for theme and mode for live-preview. Suggest corrected key case or hyphens, matching suffixes or a key within two edits for names at least four characters long. | `app/src/shared/config.ts` `app/src/main/main.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-150 | Allow signed decimal numbers including .5 or 1. but reject exponent notation and quoted numbers for numeric settings. | `app/src/shared/config.ts` `app/src/main/main.ts` | Disposable profile test<br>Blood: `blood/app/config_tests.blood` | works |
| CFG-151 | Under General, expand Config file in Advanced to see the path and actions. Expose the expanded state to assistive technology. | `app/src/renderer/settings.ts` | Keyboard and accessibility test<br>Blood: `blood/app/proof/settings_keys.py` | works |

## Source editing

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| SRC-01 | Insert HTML comments with Command+/ in Markdown. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_native.py` | works |
| SRC-02 | Wrap selected prose when typing a backtick, asterisk, underscore, tilde or dollar sign. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_native.py` | works |
| SRC-03 | Turn a second wrapping asterisk into bold. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_native.py` | works |
| SRC-04 | Continue a nonempty list on Enter. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SRC-05 | Leave an empty item on Enter. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-06 | Indent a whole list item with Tab. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SRC-07 | Outdent it with Shift+Tab. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SRC-08 | Go to a source line with Control+G. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` `app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SRC-09 | Fold a heading section. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SRC-10 | Fold a code fence. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-11 | Fold frontmatter. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-12 | Unfold the current region. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-13 | Fold all sections. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-14 | Unfold all regions. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-15 | Reveal folded Find results. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_native.py` | works |
| SRC-16 | Restore folds after switching tabs. | `app/src/renderer/folding.ts`<br>`app/test/folding.test.ts` `app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-17 | Enter leaves a two-item list and Tab nests an ordered item through the real keymap. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-18 | Typing a delimiter over a selection wraps it, and plain typing is left alone. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_native.py` | works |
| SRC-19 | Live shows code in link labels, opens bare URLs and jumps to footnotes without changing the source. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test<br>Blood: Live widget checks belong with the Live proofs. | missing |
| SRC-20 | A click in a rendered code block puts the caret on the clicked line and keeps the line in place. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test<br>Blood: Live widget checks belong with the Live proofs. | missing |
| SRC-21 | An image stays on screen and nothing below it moves while its source is edited in Live. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test<br>Blood: Live widget checks belong with the Live proofs. | missing |
| SRC-22 | The first frame of Live shows no raw Markdown on a returning tab or after switching from Source. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test<br>Blood: Live widget checks belong with the Live proofs. | missing |
| SRC-23 | The first block command waits for its parser and then edits the current document. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test<br>Blood: Live widget checks belong with the Live proofs. | missing |
| SRC-24 | Source wrapping and line numbers are optional, and the defaults are the layout as it was. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SRC-25 | Command-click opens the original URL pasted over a selection in Live. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` | Data-driven test<br>Blood: Live widget checks belong with the Live proofs. | missing |
| SRC-26 | Enter on an empty item leaves the list, including the second item of a two-item list. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-27 | Enter still continues lists, tasks and quotes. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-28 | Tab nests an ordered item by the width its parent needs. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-29 | Tab moves an item with its continuation lines and children, and touches no other line. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-30 | Tab on several selected items moves them together. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-31 | Tab excludes the item at the selection's last column zero. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-32 | List Tab consumes safely on first list items and declines outside list items. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: First-item and non-list handling need separate checks. | missing |
| SRC-33 | Typing a Markdown delimiter over a selection wraps it in one undo step and touches nothing else. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_native.py` | works |
| SRC-34 | The wrap declines with no selection, for other characters, and in code, metadata and JSX. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: `blood/pkg/session/commands_tests.blood`. Protected metadata and JSX need native typing checks. | partly |
| SRC-35 | With several cursors, each selection is wrapped and each empty cursor types the character. | `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor-headings.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-bindings.test.ts` | Data-driven test<br>Blood: Multiple selections and shortcut coverage remain incomplete. | missing |
| SRC-36 | Tab snapshots retain history and byte format without serializing the document. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test<br>Blood: History retention and serialization need session checks. | missing |
| SRC-37 | Large histories keep the newest events instead of losing every undo. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test<br>Blood: History retention and serialization need session checks. | missing |
| SRC-38 | History containing a multi-megabyte deletion keeps undo and redo. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-39 | Tab snapshots keep more than 100 small writing actions and their redo. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-40 | Spreadsheet paste isolates a GFM table between existing CRLF lines and undoes in one step. | `app/src/renderer/editor-history.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-history.test.ts` | Data-driven test<br>Blood: `blood/pkg/session/commands_tests.blood`. The clipboard proof belongs with the paste work. | partly |
| SRC-41 | Source entry preserves scrolling after the first editor measurement. | `app/src/main/markdown.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-restore-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/mode_place.py` | works |
| SRC-42 | Editor changes reproduce the exact source in main for each source fixture. | `app/src/renderer/editor-text.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/edit-sync.ts` `app/src/renderer/editor.ts`<br>`app/test/editor-text.test.ts` | Data-driven test<br>Blood: History retention and serialization need session checks. | missing |
| SRC-43 | Fold from the middle of a heading section and unfold without source edits. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-44 | Code fences and frontmatter fold at a cursor inside them. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-45 | Fold commands read the current frontmatter delimiters on demand. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test<br>Blood: Dynamic metadata boundaries need an edit test. | missing |
| SRC-46 | Read-only source can still fold and unfold. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test<br>Blood: Read-only notes cannot enter Source. | missing |
| SRC-47 | Heading fold does not cross blockquote boundaries and fold-all skips redundant nested ranges. | `app/src/renderer/folding.ts` `app/src/renderer/editor.ts`<br>`app/test/folding.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/fold_tests.blood` | works |
| SRC-48 | Wrap prose selections in matching square brackets or parentheses when typing the opening character. | `app/src/renderer/editor.ts` `app/src/renderer/editor-bindings.ts` | Interaction test<br>Blood: `blood/app/proof/source_native.py` | works |
| SRC-49 | Match and close brackets, indent on input and show a drop cursor. Leave HTML tag auto-closing off. | `app/src/renderer/editor.ts` `app/src/renderer/editor-bindings.ts` | Interaction test<br>Blood: No drop cursor or complete delimiter handling. | missing |
| SRC-50 | Allow multiple selections and place the search panel at the top with a 64 px reveal margin. | `app/src/renderer/editor.ts` `app/src/renderer/editor-bindings.ts` | Interaction test<br>Blood: Multiple selections and shortcut coverage remain incomplete. | missing |
| SRC-51 | Escape collapses an editor selection first, then returns to Read when no editor control handles it. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/app/proof/source_keys.py` | works |
| SRC-52 | Use a plain wrapped editor without line numbers or Markdown highlighting for COMMIT_EDITMSG, MERGE_MSG, SQUASH_MSG, TAG_EDITMSG and NOTES_EDITMSG. | `app/src/renderer/editor.ts` | Interaction test<br>Blood: Git job styling remains unverified. | missing |
| SRC-53 | Use Command+Z and Command+Shift+Z for undo and redo in the focused editor. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts` | Interaction test<br>Blood: `blood/app/proof/source_native.py` | works |
| SRC-54 | Use the movement, selection, deletion and line editing bindings in Mac shortcuts. Reserve app shortcuts for formatting, navigation and changes. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts` | Interaction test<br>Blood: Multiple selections and shortcut coverage remain incomplete. | missing |
| SRC-55 | Use Command+D for the next occurrence and Command+Shift+L for all matches. Undo and redo selection changes separately. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/renderer/editor.ts` | Interaction test<br>Blood: Multiple selections and shortcut coverage remain incomplete. | missing |
| SRC-56 | Highlight editor fences for JavaScript/ecmascript/js/node/mjs/cjs, JSX, TypeScript/ts/mts/cts, TSX, HTML/xhtml/htm, CSS, SCSS, Sass, LESS/less, JSON/json5/jsonc, YAML/yml, TOML. | `app/src/renderer/editor.ts` | Syntax fixture comparison<br>Blood: The editor lacks an alias-by-alias fixture. | missing |
| SRC-57 | Highlight editor fences for XML/rss/wsdl/xsd/svg/xsl, Vue, Markdown/md/mdx, SQL/postgresql/postgres/mysql/sqlite/plsql/mssql, Python/py/py3, Rust/rs, Go/golang, C, C++/cpp/c++/cc/cxx, Java, PHP, C#/csharp/cs. | `app/src/renderer/editor.ts` | Syntax fixture comparison<br>Blood: The editor lacks an alias-by-alias fixture. | missing |
| SRC-58 | Highlight editor fences for Kotlin/kt/kts, Scala, Objective-C/objective-c/objc, Objective-C++/objective-c++/objc++, Dart, Swift, Ruby/rb/rake/jruby, Shell/bash/sh/zsh/shellscript/console, PowerShell/ps/ps1/pwsh, Diff/patch, Dockerfile/docker, Protobuf/proto. | `app/src/renderer/editor.ts` | Syntax fixture comparison<br>Blood: The editor lacks an alias-by-alias fixture. | missing |
| SRC-59 | Highlight editor fences for Lua, Haskell/hs, Clojure/clj/cljs, Erlang/erl, OCaml/ml, F#/fsharp/fs, R/rscript, Julia/jl, Perl/pl, Groovy, CMake, LaTeX/tex. | `app/src/renderer/editor.ts` | Syntax fixture comparison<br>Blood: The editor lacks an alias-by-alias fixture. | missing |
| SRC-60 | Highlight editor fences for Properties/ini/properties/dotenv/env/cfg/conf, Nginx, WebAssembly/wasm/wat/wast. | `app/src/renderer/editor.ts` | Syntax fixture comparison<br>Blood: The editor lacks an alias-by-alias fixture. | missing |

## Side by side

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| SIDE-01 | Track source scrolling in the preview. | `app/src/renderer/pane.ts` `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SIDE-02 | Track preview scrolling in source. | `app/src/renderer/pane.ts` `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Interaction test<br>Blood: `blood/app/proof/side_keys.py` checks both directions, four-point keyboard steps, Home, limits and focus release. | works |
| SIDE-03 | Start Markdown preview delay at 110 ms. | `app/src/renderer/scroll-sync.ts` `app/src/renderer/preview-delay.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Timed fixture test<br>Blood: `blood/app/proof/side_keys.py` checks Markdown and MDX refresh after typing and undo. No frame deadline measured. | missing |
| SIDE-04 | Start MDX preview delay at 200 ms. | `app/src/renderer/scroll-sync.ts` `app/src/renderer/preview-delay.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Timed fixture test<br>Blood: `blood/app/proof/side_keys.py` checks Markdown and MDX refresh after typing and undo. No frame deadline measured. | missing |
| SIDE-05 | Use four times the previous render cost rounded up with a 30 ms floor and the initial delay as ceiling. | `app/src/renderer/scroll-sync.ts` `app/src/renderer/preview-delay.ts`<br>`app/test/scroll-sync.test.ts` `app/test/preview-delay.test.ts` | Timed fixture test<br>Blood: `blood/app/proof/side_keys.py` checks Markdown and MDX refresh after typing and undo. No frame deadline measured. | missing |
| SIDE-06 | Resize the preview divider by 4 percentage points with Left or Right. | `app/src/renderer/pane.ts` `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-sync.test.ts` | Interaction test<br>Blood: `blood/app/proof/side_keys.py` checks both directions, four-point keyboard steps, Home, limits and focus release. | works |
| SIDE-07 | Reset the preview divider to 50 percent with Home. | `app/src/renderer/pane.ts` `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-sync.test.ts` | Interaction test<br>Blood: `blood/app/proof/side_keys.py` checks both directions, four-point keyboard steps, Home, limits and focus release. | works |
| SIDE-08 | Apply pane styles to every instance without duplicating template IDs. | `app/src/renderer/scroll-sync.ts`<br>`app/test/pane-styles.test.ts` | Interaction test<br>Blood: Multiple previews need style checks. | missing |
| SIDE-09 | The preview wait is never longer than the fixed delay it replaced. | `app/src/renderer/preview-delay.ts` `app/src/renderer/scroll-sync.ts`<br>`app/test/preview-delay.test.ts` | Timed fixture test<br>Blood: `blood/app/proof/side_keys.py` checks Markdown and MDX refresh after typing and undo. No frame deadline measured. | missing |
| SIDE-10 | Deep Split scrolling finds the same passage with bounded geometry reads. | `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-geometry.test.ts` | Interaction test<br>Blood: `blood/app/proof/side_keys.py` checks deep scrolling. Geometry reads remain uncounted. | missing |
| SIDE-11 | BlockAnchor skips .change-deleted markers without sourceEnd instead of returning NaN. | `app/src/renderer/scroll-sync.ts`<br>`app/test/scroll-geometry.test.ts` | Interaction test<br>Blood: Needs a watched deletion. | missing |
| SIDE-12 | Source blocks retain position across modes, late layout and Back navigation. | `app/src/renderer/scroll-sync.ts` `app/src/main/markdown.ts`<br>`app/test/scroll-sync.test.ts` | Interaction test<br>Blood: `blood/app/proof/mode_place.py` checks mode changes. Back after late layout remains open. | missing |
| SIDE-13 | Clamp the preview divider to 20 through 80 percent. | `app/src/renderer/pane.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand<br>Blood: `blood/app/proof/side_keys.py` checks both directions, four-point keyboard steps, Home, limits and focus release. | works |
| SIDE-14 | Restore the saved preview ratio. | `app/src/renderer/pane.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand<br>Blood: `blood/app/proof/side-editor` checks restart and double-click. | works |
| SIDE-15 | Reset preview width to 50 percent on double-click. | `app/src/renderer/pane.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand<br>Blood: `blood/app/proof/side-editor` checks restart and double-click. | works |
| SIDE-16 | Report preview rendering failures without discarding the source. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No injected preview failure. | missing |

## Live Preview

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| LIVE-01 | Show source under the caret and render surrounding Markdown. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture<br>Blood: `blood/pkg/page/source_tests.blood` | partly |
| LIVE-02 | Disable Live rendering above 250,000 UTF-16 units of editor text. Keep the Live mode and wrapped layout selected. | `app/src/renderer/editor.ts` `app/src/shared/live-preview.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-03 | Always wrap Live text. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture<br>Blood: No mapped proof | missing |
| LIVE-04 | Always hide line numbers in Live. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Headless picture<br>Blood: No mapped proof | missing |
| LIVE-05 | Keep the old image visible until its replacement loads. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-06 | Open links with Command+click. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-07 | Jump between footnotes and references with Command+click. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts` `app/src/shared/types.ts`<br>`app/test/live-widget-state.test.ts` `app/test/editing-dom.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-08 | Open a Live image with Option+click. | `app/src/renderer/live.ts`<br>`app/test/engine-upgrades-dom.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-09 | Keep the rendered fence intact when dragging a selection more than 4 px. | `app/src/renderer/live.ts`<br>`app/test/engine-upgrades-dom.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-10 | Map a rendered table click back to its source cell. | `app/src/renderer/pane.ts` `app/src/renderer/live.ts`<br>`app/test/daily-driver-dom.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-11 | Restore Live rendering when the length falls to 250,000 or less. | `app/src/renderer/editor.ts` `app/src/shared/live-preview.ts`<br>`app/test/daily-driver-dom.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-12 | Large Live fragments have a byte budget and an oversized widget cannot evict its neighbors. | `app/src/renderer/live-block-cache.ts` `app/src/renderer/live.ts`<br>`app/test/live-block-cache.test.ts` | Keep large previews responsive. | not applicable: old internals |
| LIVE-13 | The incremental Live context equals a whole-document scan after every seeded edit. | `app/src/renderer/reference-context.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/live.ts`<br>`app/test/live-context-incremental.test.ts` | Editor interaction test<br>Blood: `blood/pkg/page/source_tests.blood` | partly |
| LIVE-14 | Typing letters rescans only the edited block, and stays equal to a whole-document scan. | `app/src/renderer/reference-context.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/live.ts`<br>`app/test/live-context-incremental.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-15 | Edits that reach back into the block above, or move the front matter edge, stay equal to a whole scan. | `app/src/renderer/reference-context.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/live.ts`<br>`app/test/live-context-incremental.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-16 | Live tree work per keystroke does not grow with the document. | `app/src/renderer/reference-context.ts` `app/src/renderer/mdx-syntax.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/live.ts`<br>`app/test/live-context-incremental.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-17 | Image and table fragments use document reference definitions, including titles. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-18 | Table Tab never changes a read-only buffer. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-19 | Table cell clicks map header and body columns, skipping the delimiter row. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-20 | A Live table renders its rows without container prefixes. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-21 | Reference definitions inside containers keep their destinations and multiline titles. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-22 | Widget context excludes code, explicit destinations and unused alt labels. | `app/src/shared/render-core.ts` `app/src/renderer/reference-context.ts` `app/src/renderer/tables.ts` `app/src/renderer/live.ts`<br>`app/test/live-context.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-23 | Keep Live rendering after edits and selection changes consistent with a full render. | `app/src/renderer/live.ts`<br>`app/test/live-state-oracle.test.ts` | Editor interaction test<br>Blood: `blood/pkg/page/source_tests.blood` | partly |
| LIVE-24 | Plain Markdown HTML code excludes Live math, including multiline code elements. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Headless picture<br>Blood: No mapped proof | missing |
| LIVE-25 | Moving a document invalidates Live resource URLs without changing source. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-26 | A definition edit invalidates only the widgets that use it. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-27 | An empty link label stays visible source and the caret can leave it. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-28 | Live renders what sits inside a link label, and shows the source again under the caret. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-29 | Live gives indented code the code look and leaves its text alone. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-30 | Live makes bare URLs and autolinks links, with the address they open. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-31 | Live resolves reference links against the document and leaves undefined brackets alone. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-32 | Live marks footnote references and note labels without hiding them. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-33 | Live strikes text between single tildes, as Read does. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-34 | A click in rendered fenced code maps to the same character of the source. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-35 | The first Live decorations cover the region the view is about to show. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-36 | Live hides multi-space and tab whitespace after ATX #, blockquote >, and task - markers safely. | `app/src/shared/render-core.ts` `app/src/renderer/mdx-syntax.ts` `app/src/renderer/inline-commands.ts` `app/src/renderer/live.ts`<br>`app/test/live-widget-state.test.ts` | Editor interaction test<br>Blood: No mapped proof | missing |
| LIVE-37 | Explain when a large file disables Live Preview or an edit cannot be checked for MDX syntax. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| LIVE-38 | Refresh the Live outline after a 180 ms delay. | `app/src/renderer/pane.ts` | Timed fixture test<br>Blood: No mapped proof | missing |

## Format menu and tables

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| FMT-01 | Apply a successful formatting edit in one undo step. Leave protected ranges unchanged. | `app/src/renderer/editor.ts` `app/src/renderer/source-transaction.ts` `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/session/commands_tests.blood` | partly |
| FMT-02 | Skip blank lines in multiline block toggles. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-03 | Keep a common quote and indentation prefix around inserted fences. Enclose list markers as code and refuse mixed prefixes. | `app/src/renderer/block-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-04 | Choose a longer delimiter when inline code contains backticks. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-05 | Escape unmatched closing brackets in link labels. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-06 | Append the next unused footnote definition without renumbering existing notes. | `app/src/renderer/block-commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-commands.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-07 | Move to the next cell with Tab without reformatting. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts`<br>`app/test/table-commands.test.ts` `app/test/tables.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| FMT-08 | Move to the previous cell with Shift+Tab. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts`<br>`app/test/table-commands.test.ts` `app/test/tables.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-09 | Keep untouched cells byte-identical during structural edits. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts`<br>`app/test/table-commands.test.ts` `app/test/tables.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-10 | Prevent stale task positions from changing a different task after insertion. | `app/src/renderer/tasks.ts`<br>`app/test/editor-r2.js` `app/test/editor-smoke.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-11 | Move to the same column of the next row on Enter. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-12 | Insert a literal HTML break with Shift+Enter. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-13 | Append a padded row at the end on Enter. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-14 | Toggle Bold on the selection with Command+B. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| FMT-15 | Toggle Italic on the selection with Command+I. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| FMT-16 | Toggle Strikethrough on the selection with Command+Shift+X. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-17 | Toggle Code on the selection. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-18 | Toggle Link on the selection with Command+K. | `app/src/shared/commands.ts` `app/src/renderer/inline-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| FMT-19 | Apply Heading 1 at the current line or selection with Control+Command+1. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| FMT-20 | Apply Heading 2 at the current line or selection with Control+Command+2. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-21 | Apply Heading 3 at the current line or selection with Control+Command+3. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-22 | Apply Heading 4 at the current line or selection with Control+Command+4. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-23 | Apply Heading 5 at the current line or selection with Control+Command+5. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-24 | Apply Heading 6 at the current line or selection with Control+Command+6. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-25 | Apply Body at the current line or selection with Control+Command+0. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-26 | Apply Bulleted List at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-27 | Apply Numbered List at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-28 | Apply Task List at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-29 | Apply Block Quote at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-30 | Apply Code Block at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| FMT-31 | Apply Horizontal Rule at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-32 | Apply Insert Footnote at the current line or selection. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-33 | Change only the task marker on each selected task with Command+L. | `app/src/shared/commands.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` `app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| FMT-34 | Apply Add Row Above to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-35 | Apply Add Row Below to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-36 | Apply Add Column Left to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-37 | Apply Add Column Right to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-38 | Apply Delete Row to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-39 | Apply Delete Column to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-40 | Apply Move Row Up to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-41 | Apply Move Row Down to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-42 | Apply Align Left to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-43 | Apply Align Center to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-44 | Apply Align Right to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-45 | Apply No Alignment to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-46 | Apply Format Table to the current table. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| FMT-47 | Insert a Markdown table at the selection. | `app/src/shared/commands.ts` `app/src/renderer/tables.ts`<br>`app/test/writing-menu.test.ts` `app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| FMT-48 | Each tested inline style preserves final newline for each line ending. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-49 | Link insertion keeps selected mixed endings and selects its URL. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-50 | Empty inline insertions and removals retain the final-newline state. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-51 | Inline commands leave read-only state and newline-only selections alone. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-52 | Italic and Bold count the asterisks instead of trading one style for the other. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-53 | Code picks a fence longer than any backtick run inside and toggles back. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-54 | Link escapes a bracket that would end the label and still selects the URL. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-55 | Formatting selected whitespace and multiple paragraphs produces valid markup. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-56 | Format commands unwrap single tildes and underscores. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-57 | Formatting removes only matched emphasis delimiters. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-58 | Formatting unwraps one span across lines before wrapping each line. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-59 | Bold across multiple blocks keeps the heading, quote and list markers. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-60 | Each tested inline style changes only the prose in a selection across Markdown blocks. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-61 | Each tested inline style applies to all prose in a mixed selection and removes from all on the next toggle. | `app/src/renderer/inline-commands.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/block-commands.ts`<br>`app/test/inline-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-62 | Table edits preserve untouched cells for each line ending. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-63 | Table lexer splits unescaped pipes, including in code spans. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-64 | Insert table selects the first header and separates existing prose. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-65 | Deleting last column and last row keeps final newline state. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-66 | Pipe-less Tab/Shift-Tab navigate, skip delimiter and append. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-67 | Deleting the header promotes the first body row and preserves delimiter padding. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-68 | Header insertion and movement keep the delimiter in its structural position. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-69 | Empty outside columns and new rows retain a valid number of cells in pipe-less tables. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-70 | Removing the final table does not turn preceding separators into a final newline. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-71 | Quoted and list-contained table commands retain their containers. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-72 | A following list with a pipe is outside table editing. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-73 | Quoted table Tab uses parser rows and appends a quoted row. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-74 | Skip the delimiter row on Enter in a table header. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-75 | Tab and Shift-Tab starting on delimiter row skip directly to body or header. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-76 | Delete-row preserves column index and column-left/right keep caret in the added column. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-77 | FormatTable pads columns, preserves alignments, escaped pipes, code spans, prefixes, endings, and caret. | `app/src/renderer/tables.ts` `app/src/renderer/table-source.ts` `app/src/shared/commands.ts` `app/src/renderer/source-edit.ts`<br>`app/test/table-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-78 | Escaped pipes stay inside their cell. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-79 | Even backslashes leave a following pipe as a cell boundary. | `app/src/renderer/tables.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tables.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-80 | The local task list rule gives the tokens and HTML of the plugin it replaced. | `app/src/shared/task-list.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/block-commands.ts`<br>`app/test/task-list.test.ts` | Keep task controls and labels consistent. | not applicable: old internals |
| FMT-81 | One long task list costs work in proportion to its length. | `app/src/shared/task-list.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/block-commands.ts`<br>`app/test/task-list.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-82 | Checks and unchecks by ordinal across mixed list styles. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-83 | Returns null when the ordinal is out of range and never touches text. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-84 | Task ordinals exclude fenced and indented code, frontmatter, and bare markers. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-85 | Quoted, nested, and parenthesized ordered tasks use rendered order. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-86 | Task toggling changes only the marker with BOM, mixed endings, lone CR and no final newline. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/session/commands_tests.blood` | partly |
| FMT-87 | Every rendered footnote checkbox maps to its exact source marker. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-88 | Rendered task ordinals exclude display math and alert bodies use the same parser. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-89 | The first visible checkbox skips spaced YAML fences. | `app/src/renderer/tasks.ts` `app/src/shared/mdx-ranges.ts` `app/src/main/markdown.ts` `app/src/renderer/block-commands.ts`<br>`app/test/tasks.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-90 | Preserve each line ending while applying heading levels 1 through 6. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-91 | Lists preserve quote, indentation, ending and outside numbering for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-92 | Task changes only marker bytes for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-93 | Footnotes retain labels, endings, final newline for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-94 | Body and quote toggles retain other source. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-95 | Code fence exceeds embedded runs and puts caret at language. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-96 | Empty and EOF footnotes remain separated from their reference. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-97 | Commands are one undo step and retain BOM and mixed endings through redo. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-98 | Read-only rejects every source command. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-99 | Image and HTML insertions preserve dominant endings and final newline state. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-100 | Task toggling ignores code, frontmatter, imports and JSX attributes. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-101 | A footnote after a selected phrase keeps the phrase intact. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-102 | Body on plain prose does not create an undo step. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-103 | Empty last blocks preserve a missing final newline for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-104 | Undo each tested writing command in one step with byte fidelity. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-105 | Plain Markdown import and export prose does not block editing. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-106 | Block commands respect spaced frontmatter fences but allow an opening rule. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-107 | List conversions keep nested items, continuation lines and sibling numbering. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-108 | Numbering keeps a block quote and tab-indented list inside their parent. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-109 | Line navigation stays in CodeMirror coordinates for BOM, CRLF and lone CR. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts`<br>`app/test/writing-commands.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-110 | Shared command table has unique IDs and shortcuts on each platform. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/shared/config.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-discovery.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-111 | CodeMirror yields collisions to the app and keeps macOS movement and Tab indentation. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/shared/config.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-discovery.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-112 | image-folder is the only new setting and validates safe relative folders. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/shared/config.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-discovery.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-113 | Blank lines and continuation lines stay intact for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-114 | Fences stay in their container for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-115 | Insert Table keeps the selection and stands apart from its neighbours for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-116 | Heading commands absorb a setext underline for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-117 | Rules only insert separated lines for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-118 | Protected source stays unchanged for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-119 | GFM pipes split even inside code spans for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-120 | Protected endpoints and YAML fences for each line ending. | `app/src/renderer/block-commands.ts` `app/src/shared/mdx-ranges.ts` `app/src/renderer/table-source.ts`<br>`app/test/writing-edges.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-121 | Native labels come from shared definitions and retain dynamic labels. | `app/src/shared/commands.ts` `app/src/shared/html-to-markdown.ts` `app/src/main/menu.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-122 | The View menu offers the two Source layout settings, unchanged by default. | `app/src/shared/commands.ts` `app/src/shared/html-to-markdown.ts` `app/src/main/menu.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-123 | Writing menu items use the existing document and pane state. | `app/src/shared/commands.ts` `app/src/shared/html-to-markdown.ts` `app/src/main/menu.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| FMT-124 | Paste as Markdown returns converted text only for the active writable editor. | `app/src/shared/commands.ts` `app/src/shared/html-to-markdown.ts` `app/src/main/menu.ts` `app/src/renderer/block-commands.ts`<br>`app/test/writing-menu.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |

## Paste, copy and images

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| CLIP-01 | Turn a pasted web address over selected text into a link. | `app/src/renderer/editor.ts` `app/src/renderer/paste-context.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| CLIP-02 | Use angle brackets for unbalanced URL parentheses unless the URL contains angle brackets. In that case escape the parentheses. | `app/src/renderer/paste-context.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-03 | Prefer a rectangular HTML table on Paste as Markdown. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| CLIP-04 | Convert equal-width TSV with at least two rows and two columns. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-05 | Use the first row as headers. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-06 | Undo a pasted table in one step. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-07 | Accept ordinary plain text paste. | `app/src/renderer/editor.ts` `app/src/shared/html-to-markdown.ts`<br>`app/test/writing-dom.test.ts` `app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-08 | Copy the whole document without a selection. | `app/src/renderer/app.ts` `app/src/renderer/read-selection.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/writing-dom.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-09 | Use touched blocks for Markdown copied from a preview. | `app/src/renderer/app.ts` `app/src/renderer/read-selection.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/writing-dom.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-10 | Preserve the exact range for formatted preview copies. | `app/src/renderer/app.ts` `app/src/renderer/read-selection.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/writing-dom.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-11 | Strip absolute local URLs from clipboard HTML. | `app/src/renderer/app.ts` `app/src/renderer/read-selection.ts`<br>`app/test/read-interaction-dom.test.ts` `app/test/writing-dom.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-12 | Limit pasted image data to 25 MiB. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-13 | Ask to save before inserting into an untitled file. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-14 | Accept dropped images. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-15 | Leave the caret inside the empty image description after Insert Image. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Image import and filesystem test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| CLIP-16 | Link existing project images in place. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-17 | Copy outside images to assets beside the document by default. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-18 | Use root-relative URLs for Astro public/subfolder imports. | `app/src/main/image-store.ts` `app/src/main/ipc-input.ts`<br>`app/test/image-store.test.ts` `app/test/writing-dom.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-19 | Copy an image address. | `app/src/main/context-menu.ts` `app/src/renderer/editor.ts`<br>`app/test/native-context.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-20 | Reveal a local image in Finder. | `app/src/main/context-menu.ts` `app/src/renderer/editor.ts`<br>`app/test/native-context.test.ts` | Finder interaction test<br>Blood: No mapped proof | missing |
| CLIP-21 | Paste as Plain Text in an editable field. | `app/src/main/context-menu.ts` `app/src/renderer/editor.ts`<br>`app/test/native-context.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-22 | Look up selected text on macOS. | `app/src/main/context-menu.ts` `app/src/renderer/editor.ts`<br>`app/test/native-context.test.ts` | Native context menu test<br>Blood: No mapped proof | missing |
| CLIP-23 | Use Copy as Markdown on a selection or the document. | `app/src/renderer/app.ts` `app/src/renderer/editor.ts`<br>`app/test/writing-dom.test.ts` | Clipboard and source comparison<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| CLIP-24 | Use Copy as HTML on a selection or the document. | `app/src/renderer/app.ts` `app/src/renderer/editor.ts`<br>`app/test/writing-dom.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-25 | Use Copy Formatted on a selection or the document. | `app/src/renderer/app.ts` `app/src/renderer/editor.ts`<br>`app/test/writing-dom.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-26 | Preserve nested list content when converting pasted HTML. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-27 | Preserve literal backslashes before pipes in converted cells. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-28 | Clipboard drops page metadata, executable content and comments. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-29 | Plain paragraph starts stay prose after hard breaks and inline boundaries. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-30 | Clipboard HTML preserves spaces and formatting across styled runs. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-31 | A nested clipboard list stays tight. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-32 | Explicit paste prefers a rectangular HTML table and uses its first row as the header. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-33 | Explicit paste preserves TSV cells and keeps ordinary HTML conversion. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-34 | A mixed HTML selection keeps its prose and all tables. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-35 | Irregular HTML tables fall back to padded Markdown without dropping cells. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-36 | tab-indented code keeps its HTML conversion and is not detected as plain TSV. | `app/src/shared/html-to-markdown.ts` `app/src/shared/markdown-parser.ts` `app/src/renderer/editor.ts`<br>`app/test/html-to-markdown.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-37 | Pasted images use document names, relative folders and exclusive writes. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-38 | Astro public folder produces root-relative links. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-39 | File imports link project images and copy outside images once, including through symlinks. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-40 | Unsafe folders and symlink escapes cannot create outside files. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-41 | Bare public saves into the project public root. | `app/src/main/image-store.ts` `app/src/main/document-urls.ts` `app/src/renderer/editor.ts`<br>`app/test/image-store.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-42 | Only turn a URL paste into a link in eligible prose. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-43 | Read-only paste does not import image files. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Image import and filesystem test<br>Blood: No mapped proof | missing |
| CLIP-44 | A pasted URL becomes one valid link for awkward destinations and labels. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-45 | Link helpers leave ordinary text alone. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-46 | One undo restores the exact bytes after a URL paste, including a BOM and mixed line endings. | `app/src/renderer/paste-context.ts` `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/editor.ts`<br>`app/test/paste-context.test.ts` | Clipboard and source comparison<br>Blood: No mapped proof | missing |
| CLIP-47 | Enable Copy only with a selection. Offer Cut only in editable text with a selection, and Paste and Paste as Plain Text only in editable text. Keep Select All available. | `app/src/main/context-menu.ts` | Clipboard comparison<br>Blood: No mapped proof | missing |
| CLIP-48 | Offer Open Link and Copy Link for a valid link and View Image when the image can open, independently of Copy Image Address. | `app/src/main/context-menu.ts` | Interaction test<br>Blood: No mapped proof | missing |
| CLIP-49 | Limit each text and HTML clipboard payload to 50,000,000 UTF-16 units. | `app/src/main/main.ts` | Clipboard comparison<br>Blood: No mapped proof | missing |
| CLIP-50 | Report a cancelled first save before inserting an image. Distinguish partial import failures and list files saved without a link. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| CLIP-51 | Filter Insert Image to png, jpg, jpeg, gif, webp, svg and avif. | `app/src/main/main.ts` `app/src/main/image-store.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| CLIP-52 | Show a success or failure notice for code, source, heading, section, table, deletion and SVG copies. Reset temporary button feedback after 1.4 seconds. | `app/src/renderer/pane.ts` | Timed clipboard test<br>Blood: No mapped proof | missing |

## Save, review lock and file watching by ID

These results cover individual promises. The original inventory below keeps its historical labels. Proven means a named automatic check covers the promise. Open includes partial implementations and missing tests.

SAVE has 39 proven and 1 open.

| ID | Result | Evidence or gap |
| --- | --- | --- |
| `SAVE-01` | Proven | `blood/pkg/store/save_tests.blood` rejects a FIFO without waiting for a writer. |
| `SAVE-02` | Proven | `blood/pkg/store/save_tests.blood` rejects a sparse file one byte above the limit. |
| `SAVE-03` | Proven | `blood/pkg/session/protection_tests.blood` rejects an edit that exceeds the limit by one byte including the BOM. |
| `SAVE-04` | Proven | `blood/app/proof/saving.py` opens malformed UTF-8, checks the warning and verifies the original bytes. |
| `SAVE-05` | Open | The reader refuses NUL input instead of displaying it. |
| `SAVE-06` | Proven | `blood/app/proof/saving.py` refuses editing and writes a separate read-only file copy. |
| `SAVE-07` | Proven | `blood/pkg/store/save_tests.blood` checks the BOM in the resulting bytes. |
| `SAVE-08` | Proven | `blood/pkg/store/save_tests.blood` compares mixed LF, CR and CRLF bytes after editing. |
| `SAVE-09` | Proven | `blood/pkg/session/protection_tests.blood` compares the last line without a newline. |
| `SAVE-10` | Proven | `blood/pkg/text/cases_tests.blood` checks the dominant ending, every tie and empty text. |
| `SAVE-11` | Proven | `blood/pkg/session/protection_tests.blood` compares trailing spaces after paste, replace and undo. |
| `SAVE-12` | Proven | `blood/pkg/session/session_tests.blood` checks cumulative UTF-16 edit cost. |
| `SAVE-13` | Proven | `blood/pkg/session/session_tests.blood` checks two edits 1,500 ms apart. |
| `SAVE-14` | Proven | `blood/pkg/session/session_tests.blood` checks the 899 and 900 ms boundaries. |
| `SAVE-15` | Proven | `blood/pkg/session/protection_tests.blood` checks the deadline during continuous input. |
| `SAVE-16` | Proven | `blood/app/proof/watch_save.py` holds a hidden conflict past the autosave deadline. |
| `SAVE-17` | Proven | `blood/pkg/session/session_tests.blood` keeps untitled text in recovery until an exclusive creation succeeds. |
| `SAVE-18` | Proven | `blood/pkg/store/publication_tests.blood` occupies the exact sibling staging name before creation. |
| `SAVE-19` | Proven | `blood/pkg/store/disk_tests.blood` fails the file flush and checks that the previous version survives. |
| `SAVE-20` | Proven | `blood/app/proof/save_boundaries.py` records the parent sync after the swap. |
| `SAVE-21` | Proven | `blood/pkg/store/disk_tests.blood` injects a second writer during exchange. |
| `SAVE-22` | Proven | `blood/pkg/store/disk_tests.blood` checks rollback under a competing write. |
| `SAVE-23` | Proven | `blood/pkg/store/disk_tests.blood` retains the displaced bytes after a second writer wins. |
| `SAVE-24` | Proven | `blood/pkg/store/save_tests.blood` refuses occupied names, including links. |
| `SAVE-25` | Proven | `blood/pkg/store/names_tests.blood` publishes with a hard link on a simulated volume. |
| `SAVE-26` | Proven | `blood/pkg/store/names_tests.blood` rejects creation without exclusive rename or links. |
| `SAVE-27` | Proven | `blood/pkg/store/save_tests.blood` compares ACLs across three exchanges. |
| `SAVE-28` | Proven | `blood/pkg/store/save_tests.blood` compares Finder tags and other extended attributes. |
| `SAVE-29` | Proven | `blood/pkg/store/publication_tests.blood` rejects a symlink both as metadata source and as the exclusive staging destination. |
| `SAVE-30` | Proven | `blood/app/proof/save_races.py` injects an attribute warning and checks the saved bytes and status message. |
| `SAVE-31` | Proven | `blood/app/proof/actions` compares the duplicate bytes and checks the new tab. |
| `SAVE-32` | Proven | `blood/app/proof/actions` edits before moving and compares the moved file. |
| `SAVE-33` | Proven | `blood/pkg/store/publication_tests.blood` injects a cross-device refusal and verifies both paths. `blood/pkg/store/save_tests.blood` checks an occupied target on disk. |
| `SAVE-34` | Proven | `blood/pkg/store/save_tests.blood` checks capitalization, bytes and inode. |
| `SAVE-35` | Proven | `blood/app/proof/saving.py` undoes after a capitalization-only rename. |
| `SAVE-36` | Proven | `blood/app/proof/saving.py` checks the persisted pin after moving across folders. |
| `SAVE-37` | Proven | `blood/app/proof/saving.py` compares the passage and vertical offset before and after moving. |
| `SAVE-38` | Proven | `blood/app/proof/saving.py` checks the folder warning and the unchanged relative link. |
| `SAVE-39` | Proven | `blood/pkg/store/journal_tests.blood` refuses a 65th draft and preserves the oldest. |
| `SAVE-40` | Proven | `blood/pkg/store/journal_tests.blood` refuses growth beyond the aggregate limit and resumes once space is available. |

LOCK has 13 proven and 4 open.

| ID | Result | Evidence or gap |
| --- | --- | --- |
| `LOCK-01` | Proven | `blood/app/proof/review` refuses the dirty note and locks it after saving. |
| `LOCK-02` | Proven | `blood/app/proof/locked.py` checks suspended input, composition, paste, drag and the service request. |
| `LOCK-03` | Open | Creation and blocked saves are covered. Saving a separate copy of a locked conflict needs a test. |
| `LOCK-04` | Proven | `blood/app/proof/paths.py` sends Toggle Task and verifies the unchanged checkbox bytes. |
| `LOCK-05` | Open | Source folding is tested separately. Folding with the lock engaged needs a proof. |
| `LOCK-06` | Proven | `blood/app/proof/writer.py` checks the final length while locked. |
| `LOCK-07` | Open | There is no CLI jump proof for a locked note. |
| `LOCK-08` | Proven | `blood/app/proof/follow_save.py` clicks Unlock Tab and checks the lock clears. |
| `LOCK-09` | Proven | `blood/app/proof/config-files.py` toggles twice before editing. |
| `LOCK-10` | Proven | `blood/app/proof/locked.py` closes the locked note, opens it again and enters the editor. |
| `LOCK-11` | Proven | `blood/app/proof/review` checks dirty refusal, external change marks and edit refusal. `blood/app/proof/paths.py` checks forced saves. |
| `LOCK-12` | Proven | `blood/app/proof/saving.py` copies then recreates a missing locked note. |
| `LOCK-13` | Proven | `blood/app/proof/paths.py` reopens the locked path and checks its mode. |
| `LOCK-14` | Proven | `blood/app/proof/review` replaces the file atomically while locked, then attempts to edit. |
| `LOCK-15` | Proven | `blood/app/proof/review_keys.py` invokes Follow Tail and Tasks and checks the lock and bytes. |
| `LOCK-16` | Open | The dirty and blocked edit messages are tested. Image and loading messages need separate assertions. |
| `LOCK-17` | Proven | `blood/app/proof/locked.py` checks disabled native menu entries and the unlock title. |

WATCH has 15 proven and 85 open.

| ID | Result | Evidence or gap |
| --- | --- | --- |
| `WATCH-01` | Proven | `blood/pkg/page/change_tests.blood` compares the first version with two rewrites. |
| `WATCH-02` | Proven | `blood/pkg/page/change_tests.blood` checks the combined span after a second rewrite. |
| `WATCH-03` | Proven | `blood/app/proof/writer.py` checks that Mark Seen clears an active mark. |
| `WATCH-04` | Open | The one-second focus rule is untested. |
| `WATCH-05` | Open | No test counts unread changes received while away. |
| `WATCH-06` | Proven | `blood/app/proof/writer.py` checks that the final append leaves the reader at the end. |
| `WATCH-07` | Proven | `blood/app/proof/follow_save.py` scrolls away from the end and checks that following pauses. |
| `WATCH-08` | Proven | `blood/app/proof/follow_save.py` returns to the bottom and checks that following resumes. |
| `WATCH-09` | Open | No 2 MiB cutoff test. |
| `WATCH-10` | Open | The line matcher has a work budget. No word comparison budget is proven. |
| `WATCH-11` | Open | The word comparison input bound is untested. |
| `WATCH-12` | Open | The fine edit count is untested. |
| `WATCH-13` | Open | No rendering proof checks mapped underlines. |
| `WATCH-14` | Open | No rendering proof checks the gutter fallback. |
| `WATCH-15` | Open | Inline deletion excerpts are unavailable. |
| `WATCH-16` | Open | The deletion popup is unavailable. |
| `WATCH-17` | Open | There is no per-deletion restore action. |
| `WATCH-18` | Open | There is no deletion popup to dismiss. |
| `WATCH-19` | Open | Git HEAD comparison is deferred. |
| `WATCH-20` | Open | Git HEAD comparison is deferred. |
| `WATCH-21` | Open | Git HEAD comparison is deferred. |
| `WATCH-22` | Open | Git HEAD comparison is deferred. |
| `WATCH-23` | Open | Git HEAD comparison is deferred. |
| `WATCH-24` | Open | Dirty hidden notes are tested. Clean hidden quit after a rewrite still needs coverage. |
| `WATCH-25` | Proven | `blood/pkg/page/change_tests.blood` checks unchanged anchors after a long insertion. |
| `WATCH-26` | Proven | `blood/pkg/page/change_tests.blood` checks the deletion boundary and empty document. |
| `WATCH-27` | Open | Moving a block needs paired insertion and deletion assertions. |
| `WATCH-28` | Open | No test isolates a change within one long multiline paragraph. |
| `WATCH-29` | Open | The matcher compares source bytes. Equivalent BOM and CRLF fingerprints are unproven. |
| `WATCH-30` | Open | There is no ordered identity test for duplicate blocks. |
| `WATCH-31` | Open | The line matcher is bounded. Many-block memory growth has not been measured. |
| `WATCH-32` | Open | There is no reference dependency proof. |
| `WATCH-33` | Open | No quiet status is proven above the highlight limit. |
| `WATCH-34` | Open | Nested list item changes have no dedicated test. |
| `WATCH-35` | Open | Reference-only changes to lists have no dedicated test. |
| `WATCH-36` | Open | No parse counter proves reuse of the rendered text. |
| `WATCH-37` | Proven | `blood/app/saving_tests.blood` checks ranges around unchanged lines, Unicode and CRLF. |
| `WATCH-38` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-39` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-40` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-41` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-42` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-43` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-44` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-45` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-46` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-47` | Open | The line matcher does not supply this word-level comparison. |
| `WATCH-48` | Open | Git HEAD comparison is deferred. |
| `WATCH-49` | Open | Git HEAD comparison is deferred. |
| `WATCH-50` | Open | Git HEAD comparison is deferred. |
| `WATCH-51` | Open | Git HEAD comparison is deferred. |
| `WATCH-52` | Open | Git HEAD comparison is deferred. |
| `WATCH-53` | Open | Git HEAD comparison is deferred. |
| `WATCH-54` | Open | Git HEAD comparison is deferred. |
| `WATCH-55` | Open | Git HEAD comparison is deferred. |
| `WATCH-56` | Open | Git HEAD comparison is deferred. |
| `WATCH-57` | Open | Git HEAD comparison is deferred. |
| `WATCH-58` | Open | Git HEAD comparison is deferred. |
| `WATCH-59` | Open | Git HEAD comparison is deferred. |
| `WATCH-60` | Open | Git HEAD comparison is deferred. |
| `WATCH-61` | Open | Git HEAD comparison is deferred. |
| `WATCH-62` | Open | Git HEAD comparison is deferred. |
| `WATCH-63` | Open | Case-only rename has a store test. Unicode normalization variants are untested. |
| `WATCH-64` | Open | No proof covers an unavailable sibling followed by a later rename. |
| `WATCH-65` | Open | The initial watch precedes the read. Network polling after first paint is unverified. |
| `WATCH-66` | Open | No timed empty-file transition test. |
| `WATCH-67` | Open | One notification per write is unverified. |
| `WATCH-68` | Open | There is no quiet-time test for a recently modified file. |
| `WATCH-69` | Open | No test covers both empty and partial UTF-8 writes. |
| `WATCH-70` | Open | Invalid input is refused. A newer invalid revision during acceptance remains untested. |
| `WATCH-71` | Open | The final rewrite is tested. Intermediate versions have not all been checked. |
| `WATCH-72` | Open | Hidden and visible streaming behavior have not been compared together. |
| `WATCH-73` | Proven | `blood/app/proof/writer.py` repeatedly replaces the followed file and checks its final bytes and tail offset. |
| `WATCH-74` | Open | No 50-note stat and read count test. |
| `WATCH-75` | Open | Watcher failure and fallback polling are untested. |
| `WATCH-76` | Open | Directory notifications are not filtered by filename. |
| `WATCH-77` | Open | Exact notification counts are unverified. |
| `WATCH-78` | Open | No hidden-tab assertion spans a 50 ms truncate pause. |
| `WATCH-79` | Open | Recreation under a hidden tab lacks a timing proof. |
| `WATCH-80` | Open | Restoration before acceptance needs a notification test. |
| `WATCH-81` | Proven | `blood/pkg/session/protection_tests.blood` rejects a stale disk choice and supplies the newer version. |
| `WATCH-82` | Open | The delayed sync case needs an explicit watch-mark test. |
| `WATCH-83` | Open | No test replaces the new inode immediately after an acknowledged save. |
| `WATCH-84` | Proven | `blood/app/proof/rename_watch.py` checks the new name and unchanged locked reader bytes. |
| `WATCH-85` | Open | Retargeting a symlink does not establish a new folder watch in the tests. |
| `WATCH-86` | Open | No concurrent auto-reload coalescing proof. |
| `WATCH-87` | Proven | `blood/app/proof/rename_watch.py` rejects backup and hidden names. |
| `WATCH-88` | Proven | `blood/app/proof/returned.py` restores the baseline while another tab is selected. |
| `WATCH-89` | Open | Move resets marks. Git status is deferred. |
| `WATCH-90` | Open | Change counts are tested. The Git explanation is unavailable. |
| `WATCH-91` | Open | There is no 180 ms mark refresh proof. |
| `WATCH-92` | Open | The menu actions wrap. Physical shortcut dispatch is unverified. |
| `WATCH-93` | Open | Viewport change counts and jumps are unavailable. |
| `WATCH-94` | Open | Inline deletion display is unavailable. |
| `WATCH-95` | Proven | `blood/app/proof/follow_save.py` starts at the bottom, pauses, jumps and stops from the footer. |
| `WATCH-96` | Open | No bounded deletion excerpt collection. |
| `WATCH-97` | Open | The word-mark work budget is unavailable. |
| `WATCH-98` | Open | The app uses an 80 ms check. The other timing stages are unverified. |
| `WATCH-99` | Open | No exponential watch retry and network polling proof. |
| `WATCH-100` | Open | Git HEAD comparison is deferred. |

## Saving and data safety

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| SAVE-01 | Read only regular files through nonblocking handles. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/save_tests.blood` | partly |
| SAVE-02 | Reject reads above 64 MiB. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-03 | Reject editor submissions above 64 MiB of UTF-8 at the document boundary. | `app/src/main/ipc-input.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-04 | Open invalid UTF-8 read-only in the GUI. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | File and dialog interaction test<br>Blood: `blood/pkg/store/open_tests.blood` | partly |
| SAVE-05 | Open NUL-containing text read-only. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-06 | Open unwritable files read-only. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-07 | Preserve the UTF-8 BOM. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SAVE-08 | Preserve each existing line ending. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SAVE-09 | Preserve absence of a final newline. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-10 | Use the dominant ending for new lines and LF on ties. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-11 | Keep trailing whitespace intact. | `app/src/main/files.ts` `app/src/renderer/pane.ts`<br>`app/test/files.test.ts` `app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-12 | Allow the first automatic save of a file opened for reading after 12 cumulative changed characters. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Timed filesystem test<br>Blood: No mapped proof | missing |
| SAVE-13 | Also allow it after consecutive edits at least 1,500 ms apart. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Timed filesystem test<br>Blood: No mapped proof | missing |
| SAVE-14 | Schedule eligible autosave after 900 ms idle. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Timed filesystem test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SAVE-15 | Limit continuous typing delay to 5 seconds before retry constraints. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Timed filesystem test<br>Blood: No mapped proof | missing |
| SAVE-16 | Suspend autosave during a disk conflict. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | File and dialog interaction test<br>Blood: `blood/pkg/session/session_tests.blood` | partly |
| SAVE-17 | Require a destination for untitled documents. | `app/src/shared/first-autosave.ts` `app/src/renderer/pane.ts`<br>`app/test/first-autosave.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-18 | Write replacements to exclusive sibling temporary files. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-19 | Flush file data before publishing. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-20 | Sync the parent directory after publication. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-21 | Compare displaced bytes after atomic exchange where supported. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/model_tests.blood` | partly |
| SAVE-22 | Roll back conflicting exchanges. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/model_tests.blood` | partly |
| SAVE-23 | Keep a named conflict copy if rollback races. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/model_tests.blood` | partly |
| SAVE-24 | Use exclusive publication for new files. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/model_tests.blood` | partly |
| SAVE-25 | Use a hard link if exclusive rename is unavailable. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-26 | Fail safely when neither publication method is available. | `app/src/main/files.ts` `app/native/src/file_exchange.rs`<br>`app/test/save-exchange.test.ts` `app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-27 | Preserve macOS ACLs. | `app/native/src/file_metadata.rs` `app/src/main/file-metadata.ts`<br>`app/test/file-metadata.test.ts` `app/test/metadata-warning.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-28 | Preserve Finder tags and other extended attributes. | `app/native/src/file_metadata.rs` `app/src/main/file-metadata.ts`<br>`app/test/file-metadata.test.ts` `app/test/metadata-warning.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-29 | Refuse to follow metadata source or target symlinks. | `app/native/src/file_metadata.rs` `app/src/main/file-metadata.ts`<br>`app/test/file-metadata.test.ts` `app/test/metadata-warning.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/save_tests.blood` | partly |
| SAVE-30 | Report metadata failures to the user. | `app/native/src/file_metadata.rs` `app/src/main/file-metadata.ts`<br>`app/test/file-metadata.test.ts` `app/test/metadata-warning.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-31 | Duplicate current text into a new file and tab. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SAVE-32 | Save pending edits before moving. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| SAVE-33 | Require exclusive same-volume rename. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-34 | Support capitalization-only renames. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-35 | Keep undo history across moves. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-36 | Retain the pin across moves. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-37 | Retain scroll position across moves. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-38 | Warn about relative links after folder changes without rewriting them. | `app/src/main/file-actions.ts` `app/native/src/file_move.rs`<br>`app/test/file-actions.test.ts` `app/test/files-tabs-dom.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-39 | Keep at most 64 drafts in recovery. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-40 | Bound the journal at 512 MiB. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-41 | Restore recoverable unsaved work after interruption. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | File and dialog interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SAVE-42 | Compare disk and local text before resolving conflicts. | `app/src/shared/three-way-merge.ts` `app/src/renderer/conflict-comparison.ts`<br>`app/test/three-way-merge.test.ts` `app/test/data-safety-dom.test.ts` | File and dialog interaction test<br>Blood: `blood/pkg/session/session_tests.blood` | partly |
| SAVE-43 | Choose Use disk version to reload incoming text. | `app/src/renderer/pane.ts` `app/src/main/main.ts`<br>`app/test/three-way-merge.test.ts` `app/test/data-safety-dom.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-44 | Offer Keep mine for the edited version. | `app/src/shared/three-way-merge.ts` `app/src/renderer/conflict-comparison.ts`<br>`app/test/three-way-merge.test.ts` `app/test/data-safety-dom.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-45 | Limit three-way merge inputs to 4,000,000 characters. | `app/src/shared/three-way-merge.ts` `app/src/renderer/conflict-comparison.ts`<br>`app/test/three-way-merge.test.ts` `app/test/data-safety-dom.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-46 | Wait for exports before tearing down the renderer. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-47 | Stop waiting after 20 seconds for export or print jobs during quit. | `app/src/main/lifecycle.ts`<br>`app/test/lifecycle.test.ts` | Timed filesystem test<br>Blood: No mapped proof | missing |
| SAVE-48 | Suggest the previous document's folder on first save. | `app/src/main/main.ts` `app/src/main/files.ts`<br>`app/test/files-tabs-dom.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-49 | Delay recovery journal writes by 2 seconds. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Timed filesystem test<br>Blood: No mapped proof | missing |
| SAVE-50 | Create private recovery files with mode 0600. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-51 | Ignore recovered records above 384 MiB plus 16 KiB. | `app/src/main/recovery-journal.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-52 | Copy the absolute file path. | `app/src/main/main.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Clipboard comparison<br>Blood: No mapped proof | missing |
| SAVE-53 | Copy the Git-root-relative file path. | `app/src/main/main.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Clipboard comparison<br>Blood: No mapped proof | missing |
| SAVE-54 | A file that is still being written is not reported missing, and its text arrives once it settles. | `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/busy-file.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-55 | Saving while the file is still being written is a conflict that keeps both versions. | `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/busy-file.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/model_tests.blood` | partly |
| SAVE-56 | Restore every byte after a one-line edit and undo in each encoding fixture. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SAVE-57 | New and pasted line breaks use the dominant original ending, with LF on ties. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-58 | Deleting mixed line breaks and grouped edits restore their original endings. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-59 | Simultaneous edits retain the endings outside each changed range. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-60 | Disk reload can replace only endings or the BOM without showing them. | `app/src/renderer/byte-text.ts` `app/src/main/files.ts`<br>`app/test/byte-text.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/session/session_tests.blood` | partly |
| SAVE-61 | Read retries a replacement or write during reading. | `app/src/main/files.ts`<br>`app/test/concurrent-files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-62 | Continuous changes during reading are bounded and cannot authorize a save. | `app/src/main/files.ts`<br>`app/test/concurrent-files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-63 | The disk comparison follows symlink checks immediately before replacement. | `app/src/main/files.ts`<br>`app/test/concurrent-files.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/save_tests.blood` | partly |
| SAVE-64 | A cached baseline still protects bytes written just before the exchange. | `app/src/main/files.ts`<br>`app/test/concurrent-files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-65 | Saving a conflict copy preserves incoming bytes and refuses the original or its symlink. | `app/src/main/conflict-copy.ts` `app/src/main/files.ts`<br>`app/test/conflict-copy.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-66 | Keep pending edits available while the disk conflict banner is open. | `app/src/renderer/pane.ts` `app/src/main/markdown.ts` `app/src/main/files.ts`<br>`app/test/data-safety-dom.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/session/session_tests.blood` | partly |
| SAVE-67 | Document and export publication attempt directory sync without failing on sync errors. | `app/src/main/files.ts` `app/src/main/export-write.ts`<br>`app/test/directory-sync.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-68 | Registry retains independent sessions and never reuses a removed identity. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-69 | A missing edit requests the newest exact snapshot and a late edit cannot overwrite it. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-70 | A slow main is not given a second copy, and a delta built on other text is replaced whole. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Keep the current revision intact. | not applicable: old internals |
| SAVE-71 | Retired render paths are released after replacement, Save As, and Move. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Keep the current revision intact. | not applicable: old internals |
| SAVE-72 | An old render reply after a newer edit cannot replace the current preview. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-73 | Removing a session rejects its pending render without affecting another session. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-74 | Two sessions save independent exact bytes and disk revisions at once. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-75 | A queued stale save cannot write after a newer edit. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-76 | A disk conflict or read-only reason in one session does not block another save. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: `blood/app/proof/actions` | partly |
| SAVE-77 | Clean accepted rewrites retain the first unseen baseline until Mark Seen. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-78 | Dirty and explicit conflict reloads do not start watch highlights. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-79 | Reading the same HEAD text again keeps the baseline and its generation. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-80 | Save As clears the baseline associated with the previous file. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-81 | A read-opened file prompts on immediate close, and explicit save releases the session guard. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-82 | Explicit reading actions keep normal autosave. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-83 | Report a missing parent or a directory in the way when recreating a file. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-84 | A document edited after settlement explains why Rename cannot proceed. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-85 | A large save can finish after the small-save deadline. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Timed filesystem test<br>Blood: No mapped proof | missing |
| SAVE-86 | A stalled save keeps other documents usable and cannot publish after its deadline. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Timed filesystem test<br>Blood: No mapped proof | missing |
| SAVE-87 | A renderer crash between disk acceptance and reload preserves the original conflict. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-88 | HeadChanges watches Git HEAD live, notifies onHeadChanged when baseline changes, and stops when disabled. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-89 | Make nonempty unsaved stream text eligible for recovery after EOF. Check journal persistence separately. | `app/src/main/document-session.ts` `app/src/main/main.ts`<br>`app/test/document-session.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-90 | Dormant saves retain incoming text and resolve old-path changes after Save As. | `app/src/renderer/app.ts` `app/src/main/files.ts`<br>`app/test/dormant-save.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-91 | Clear a dormant pin's missing notice after Save As or Recreate. | `app/src/renderer/app.ts` `app/src/main/files.ts`<br>`app/test/dormant-save.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-92 | Relative resources produce one conservative move notice without rewriting text. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-93 | Copy Relative Path uses the Git root and refuses a non-repository. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Clipboard comparison<br>Blood: No mapped proof | missing |
| SAVE-94 | Move preserves exact bytes at an unused destination. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-95 | Move rejects a changed source, changed destination and symlink without losing either file. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/save_tests.blood` | partly |
| SAVE-96 | Exclusive rename refuses a destination created after dialog validation. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-97 | Cross-volume move refuses to copy and remove the source. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-98 | Session move retains identity, revision and CLI waiters, resets baseline/git status, and reattaches its watcher. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-99 | Duplicate writes the current exact buffer and leaves the original untouched on success and failure. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-100 | Move preserves an occupied destination even when it is replaced at the rename boundary. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-101 | A clean read-only UTF-8 document can move without writing its contents. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-102 | Case-only renames work on a case-insensitive filesystem and restore the original name on failure. | `app/src/main/file-actions.ts` `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/file-actions.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-103 | Never overwrite a new arrival during hard-link publication. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-104 | Exclusive rename errors other than unsupported never reserve a destination. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-105 | A hard link publishes draft saves, Save As, Recreate and Duplicate. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-106 | A live move requires exclusive rename even when the volume supports hard links. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-107 | A source replacement just before copy-tier removal is never unlinked. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-108 | A failed sync never exposes a public inode or deletes an outside writer's append. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-109 | A destination that appears first is never replaced, with or without hard links. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/model_tests.blood` | partly |
| SAVE-110 | Unlink failure after hard-link publication preserves the destination and staging file. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/file-metadata.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-111 | Concurrent writes use separate temporary files and leave one complete revision. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-112 | later: other platform. Atomic save retries temporary Windows sharing errors. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: Other platform | does not apply |
| SAVE-113 | later: other platform. An external edit during a Windows rename retry is preserved. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: Other platform | does not apply |
| SAVE-114 | Saving preserves existing private permissions. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/save_tests.blood` | works |
| SAVE-115 | Saving through a symlink updates its target and preserves the link. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/save_tests.blood` | partly |
| SAVE-116 | Saving through an aliased parent directory preserves the file and rejects a retargeted alias. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-117 | A conflicting disk revision is preserved and temporary files are removed. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/session/session_tests.blood` | partly |
| SAVE-118 | A deleted note is not silently recreated over a missing revision. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-119 | Directory watching follows repeated atomic replacement. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: `blood/app/proof/writer.py` | partly |
| SAVE-120 | Invalid input opens read-only and cannot be overwritten. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-121 | An invalid external revision cannot be replaced by a save with an old UTF-8 baseline. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-122 | Atomic save keeps xattrs, Finder tags, permissions and ACLs across repeated saves. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/save_tests.blood` | partly |
| SAVE-123 | A guarded save cannot split an existing hard link. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-124 | A writable note in a read-only folder opens with a reason. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-125 | A tiny first burst stays unsaved even after idle and repeated flushes. | `app/src/shared/first-autosave.ts` `app/src/main/files.ts`<br>`app/test/first-autosave.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-126 | Twelve edited characters or explicit save releases the first-save guard. | `app/src/shared/first-autosave.ts` `app/src/main/files.ts`<br>`app/test/first-autosave.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-127 | Separate single-character edits do not count untouched text between them. | `app/src/shared/first-autosave.ts` `app/src/main/files.ts`<br>`app/test/first-autosave.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-128 | Incoming disk updates and undo to the saved baseline do not release autosave. | `app/src/shared/first-autosave.ts` `app/src/main/files.ts`<br>`app/test/first-autosave.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-129 | Never let a different window acknowledge another document's pending text. | `app/src/main/main.ts` `app/src/main/flush-waiters.ts`<br>`app/test/flush-waiters.test.ts` | Multiwindow interaction test<br>Blood: No mapped proof | missing |
| SAVE-130 | Keep simultaneous close requests isolated when two windows have pending edits. | `app/src/main/main.ts` `app/src/main/flush-waiters.ts`<br>`app/test/flush-waiters.test.ts` | Multiwindow interaction test<br>Blood: No mapped proof | missing |
| SAVE-131 | Driver assertion exceptions reject instead of continuing. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Keep failures visible in verification. | not applicable: old internals |
| SAVE-132 | False assertions fail and input is delivered before clean quit. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Keep failures visible in verification. | not applicable: old internals |
| SAVE-133 | HTML steps call the export callback and propagate export failures. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Keep failures visible in verification. | not applicable: old internals |
| SAVE-134 | MenuQuit exercises the application quit request instead of direct driver cleanup. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Keep failures visible in verification. | not applicable: old internals |
| SAVE-135 | Save steps await the real save callback and propagate refused saves. | `app/src/main/driver.ts` `app/src/main/files.ts`<br>`app/test/lifecycle-driver.test.ts` | Keep failures visible in verification. | not applicable: old internals |
| SAVE-136 | Missing or stale flush never authorizes replacing a document. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-137 | Failed autosave blocks closing and opening another note. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-138 | Edits entered while saving block the original transition. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-139 | New edits during a discard dialog are not discarded. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-140 | Document operations run in request order even when one fails. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-141 | A missing post-save acknowledgement blocks the transition. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-142 | A clean document needs no save or discard dialog. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-143 | A clean document with a pending image insertion stays open. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-144 | Acknowledged external B cannot be overwritten by C while the renderer conflict is unresolved. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-145 | A conflict arriving during save or discard blocks a transition. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-146 | Menu quit preserves the document on failed settle and waits for cleanup before exiting. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-147 | A locked recovery draft is reported and quit still finishes. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-148 | The delayed disk acknowledgement conflict preserves real B bytes and local C on close and navigation. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-149 | Normal opens settle before refresh and present the refreshed disk payload. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-150 | Allow save, discard or cancel before closing a missing document. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-151 | Deletion discovered during autosave offers recovery instead of silently refusing quit. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-152 | Edits entered during missing-file recovery block discard. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-153 | Share and Move settle current bytes and stop when saving is cancelled or declined. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-154 | Share and Move name the action and offer only Save and Cancel. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-155 | Close reveals a conflict and accepts an explicit disk choice. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-156 | Using the disk version cannot close a file that vanished during the conflict prompt. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-157 | Close skips the save prompt for an untouched unavailable file. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/lifecycle.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-158 | A name beside a document always fits, keeps short names whole and never splits a character. | `app/src/main/file-metadata.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/long-names.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-159 | Create and resave the longest supported filename with or without exchange. | `app/src/main/file-metadata.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/long-names.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-160 | A version kept for recovery beside a document with the longest name gets a name that fits. | `app/src/main/file-metadata.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/long-names.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-161 | Moving and exporting to the longest available name work. | `app/src/main/file-metadata.ts` `app/src/main/file-actions.ts` `app/src/main/files.ts`<br>`app/test/long-names.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-162 | Metadata failure reaches the save result while content still saves. | `app/src/main/file-metadata.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/metadata-warning.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-163 | Settling a locked disk conflict requires a choice and its Save As protects the original. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-164 | Accepting an identical restored file clears the locked buffer's dirty state. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-165 | Watcher reports deletion and retains even a previously clean buffer as dirty. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-166 | Offer explicit recreation or Save As after detecting deletion at save. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-167 | Recreation refuses to replace a file that reappeared. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-168 | Unreadable files notify the renderer without replacing their buffers. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-169 | Disappearance reported while a save finishes cannot mark the buffer clean. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-170 | A read that began while the file was missing cannot undo a successful recreation. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/missing-files.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-171 | Permission-only changes update an open document in both directions. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts`<br>`app/test/permission-recovery.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-172 | File errors are one plain sentence, never a system code or path. | `app/src/main/plain-error.ts` `app/src/main/files.ts`<br>`app/test/plain-error.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-173 | SimpleMD's own save and move messages reach the user. | `app/src/main/plain-error.ts` `app/src/main/files.ts`<br>`app/test/plain-error.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-174 | Quit freezes every window before settlement and holds them through cleanup. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/quit-safety.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-175 | Quit releases every window after migration failure. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/quit-safety.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-176 | Quit waits for opens already underway and admits later opens only after cancellation. | `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/quit-safety.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-177 | A large document is read with a constant number of requests and exact bytes. | `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/read-once.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-178 | The read limit still applies before and during a read. | `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/read-once.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-179 | A signature follows every kind of change and is withheld for coarse timestamps. | `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/read-once.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-180 | Use stat for initial refresh and watch checks after the first file read. | `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/read-once.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-181 | An unclean exit offers the latest exact text and clean saves remove it. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-182 | A second crash after editing a recovered note only offers its latest checkpoint. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-183 | Quit rejects stdin during settlement and a retry is recoverable before the first edit. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-184 | Saving a recovered note starts watching its new file. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-185 | A failed recovery cleanup preserves pending text and accepts later edits. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-186 | Recovery drops a checkpoint already saved to disk and preserves a different draft. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-187 | The journal refuses another checkpoint at capacity and saves again after a draft is cleared. | `app/src/main/recovery-journal.ts` `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/main/files.ts`<br>`app/test/recovery-journal.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-188 | A replacement between comparison and publication conflicts without losing either version. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/model_tests.blood` | partly |
| SAVE-189 | A second replacement during rollback stays at the document path and names its sibling. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-190 | Unsupported exchange rechecks the revision before fallback. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-191 | Saving through a symlink preserves the link and updates its target. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/save_tests.blood` | partly |
| SAVE-192 | Saving through a symlink refuses to split the target's hard links. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-193 | One helper copies xattrs, tags and ACLs before exchanging the file. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-194 | A read-only directory cannot publish or leave a temporary file. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-195 | Preserve the original on temporary file truncation, write, chmod or close failure. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-196 | Keep the displaced version after a failed rollback or recovery step. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-197 | Leave complete files and at most one recognized temporary file after a crash at any exchange phase. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-198 | Failure creating a temporary file preserves the original. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-199 | Failure removing the verified baseline restores it before reporting conflict. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-200 | A helper failure after displacing a foreign version keeps that version under a visible name when rollback also fails. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-201 | A transient post-swap helper failure over a foreign version rolls back cleanly without orphaning it. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-202 | A helper that cannot run does not fail the save. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-203 | A helper stopped after the exchange is a finished save, not a conflict. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-204 | A failed helper still reports a foreign write as a conflict. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/save-exchange.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-205 | Fast paths handle unchanged, single-sided, and identical edits. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-206 | Merges strictly disjoint edits at top and bottom cleanly. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app<br>Blood: No mapped proof | missing |
| SAVE-207 | Preserves exact BOM, CRLF, CR, and mixed line endings without rewriting. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/merge_tests.blood` | works |
| SAVE-208 | Preserves presence or absence of trailing newline faithfully. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/merge_tests.blood` | works |
| SAVE-209 | Merges identical overlapping hunks cleanly alongside disjoint edits. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/merge_tests.blood` | works |
| SAVE-210 | Rejects overlapping edits with different text and counts distinct conflict regions. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/merge_tests.blood` | works |
| SAVE-211 | Rejects different insertions at the exact same base line index instead of guessing. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/merge_tests.blood` | works |
| SAVE-212 | Rejects insertion strictly inside a span deleted or replaced by the other side. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/merge_tests.blood` | works |
| SAVE-213 | Bails out cleanly on huge inputs without expensive diffing. | `app/src/shared/three-way-merge.ts` `app/src/main/files.ts`<br>`app/test/three-way-merge.test.ts` | Byte comparison with the old app<br>Blood: `blood/pkg/store/merge_tests.blood` | partly |
| SAVE-214 | Direct multiply linked files to Save As. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | File and dialog interaction test<br>Blood: No mapped proof | missing |
| SAVE-215 | Refuse in-place saves without write and search permission on the parent directory. | `app/src/main/files.ts`<br>`app/test/files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| SAVE-216 | Retry an ordinary failed autosave after 2, 4, 8 and 16 seconds, then every 30 seconds. | `app/src/renderer/pane.ts`<br>`app/test/data-safety-dom.test.ts` | Timed filesystem test<br>Blood: No mapped proof | missing |
| SAVE-217 | Stop automatic retries after a volume timeout. | `app/src/renderer/pane.ts`<br>`app/test/data-safety-dom.test.ts` | Timed filesystem test<br>Blood: No mapped proof | missing |
| SAVE-218 | Return status 1 and MOVE_FAILED for a failed exclusive move with non-Unicode path bytes. | `app/native/src/main.rs` `app/native/src/file_move.rs`<br>`app/native/tests/helper_args.rs` | Data-driven test<br>Blood: No mapped proof | missing |
| SAVE-219 | Default to Recover for one or several drafts. Discard cancels recovery. Open recovered text as new unsaved files. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| SAVE-220 | Report crash recovery write failure and advise saving the current text. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| SAVE-221 | After 1.5 seconds waiting for the editor, offer Wait, Use last received text or Cancel. Wait retries for four seconds before reporting the file is still busy. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| SAVE-222 | On close with a missing file, offer Recreate file, Save As, Discard and Cancel. Omit Discard when moving or sharing. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| SAVE-223 | On close with a conflict, default to Save mine as. Allow Keep mine only for unlocked writable incoming text. Omit Use disk version during move or share. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| SAVE-224 | On save failure during close, offer Save a copy or Cancel. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| SAVE-225 | Warn about relative links and images after moving to another folder. Require a different destination for Duplicate and a closed destination tab for Move. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| SAVE-226 | Report a slow volume at the default 10 second deadline. Extend saves by one second per MiB of the larger text or baseline, capped at 74 seconds total. | `app/src/main/document-deadline.ts` `app/src/main/main.ts` | Timed fixture test<br>Blood: No mapped proof | missing |
| SAVE-227 | Show Saved for 1.2 seconds, then restore Edited if dirty. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| SAVE-228 | Offer Retry and Save As on ordinary save failure. Replace Save As with Save a copy when the volume stalls. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| SAVE-229 | Offer Save As for ordinary read-only files. Suppress it under review lock or unsupported encoding. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| SAVE-230 | When a file disappears, keep the current buffer and offer Recreate file and Save As. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| SAVE-231 | Explain whether a blocked save needs write access, conflict resolution or time for a transition to finish. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| SAVE-232 | Offer View incoming changes with the same resolution actions as the conflict banner. Disable competing choices while one runs. | `app/src/renderer/pane.ts` `app/src/renderer/conflict-comparison.ts` | Interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| SAVE-233 | Compare Your version and On disk with synchronized scrolling. Distinguish identical text from changes to line endings alone. | `app/src/renderer/pane.ts` `app/src/renderer/conflict-comparison.ts` | Interaction test<br>Blood: No mapped proof | missing |
| SAVE-234 | Show the current difference and count. Hide navigation when identical and disable it for a single difference. | `app/src/renderer/pane.ts` `app/src/renderer/conflict-comparison.ts` | Interaction test<br>Blood: No mapped proof | missing |
| SAVE-235 | Stack comparison columns vertically at 600 px or narrower. Outline differing lines in forced colors. | `app/src/renderer/style.css` | Headless picture<br>Blood: No mapped proof | missing |
| SAVE-236 | Distinguish missing files, denied access, folders, full volumes and I/O errors. Give a retry message on unknown failures. | `app/src/main/plain-error.ts` | Fixture test<br>Blood: No mapped proof | missing |
| SAVE-237 | Distinguish an occupied destination, an unsupported exclusive move, a cross-device move and a general failure. Keep metadata on supported exchanges. | `app/native/src/main.rs` `app/native/src/file_metadata.rs` `app/native/src/file_move.rs` `app/native/src/file_exchange.rs` | Fixture test<br>Blood: No mapped proof | missing |
| SAVE-238 | Suggest a sibling with " copy" before the extension for Duplicate. Keep a draft extension in Save As or add .md to an extensionless suggestion. | `app/src/main/file-actions.ts` `app/src/main/main.ts` | Fixture test<br>Blood: No mapped proof | missing |
| SAVE-239 | Filter Save As to md, markdown and mdx. Use the current or draft path first, then the suggested folder or Documents. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| SAVE-240 | Save with Command+S. Use Command+Shift+S for Save As and leave the active file unchanged on cancellation. | `app/src/shared/commands.ts` `app/src/main/main.ts` `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| SAVE-241 | Allow five seconds for each metadata copy, exchange or exclusive move helper call. Distinguish unsupported operations from other failures. | `app/src/main/file-metadata.ts` `app/src/main/files.ts` | Timed fixture test<br>Blood: No mapped proof | missing |

## Watching and change marks

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| WATCH-01 | Compare clean external rewrites with the text before the first accepted change. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test<br>Blood: `blood/pkg/page/READER.md` | partly |
| WATCH-02 | Keep the baseline across later changes. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test<br>Blood: `blood/pkg/page/change_tests.blood` | works |
| WATCH-03 | Clear watch marks with Mark Seen. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test<br>Blood: `blood/pkg/page/READER.md` | works |
| WATCH-04 | Clear on return only after one continuous second visible in the focused window before leaving. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-05 | Keep updates received while away unread. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-06 | Follow the end on appended content. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test<br>Blood: `blood/pkg/page/READER.md` | partly |
| WATCH-07 | Pause following when the reader scrolls up. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-08 | Resume on returning to the end. | `app/src/main/document-session.ts` `app/src/renderer/pane.ts`<br>`app/test/watch-session.test.ts` `app/test/background-change-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-09 | Disable highlights above 2 MiB. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-10 | Limit word comparison to 65,536 cells. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-11 | Limit word comparison blocks to 20,000 units. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-12 | Limit fine edits to 24. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-13 | Underline mapped changes in Read. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-14 | Show broad or ambiguous changes in the gutter. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-15 | Limit inline deletions to 240 characters. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-16 | Copy removed text from its popup. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Clipboard comparison<br>Blood: No mapped proof | missing |
| WATCH-17 | Offer Restore where removal can be reversed. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-18 | Dismiss the popup with Escape. | `app/src/main/word-changes.ts` `app/src/shared/change-highlights.ts` `app/src/renderer/read-change-marks.ts`<br>`app/test/block-changes.test.ts` `app/test/reader-superpowers-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-19 | Compare the file with Git HEAD without writing Git state. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-20 | Disable comparison with a reason for missing HEAD or untracked files. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-21 | Bound Git reads to 25 MiB. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-22 | Debounce HEAD notifications by 150 ms. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-23 | Return to watch mode with current changes seen when disabled. | `app/src/main/git-baseline.ts`<br>`app/test/git-baseline.test.ts` `app/test/r2-reading.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-24 | A clean hidden tab whose file changed closes and quits freely, and an edited one stays protected. | `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/background-change-dom.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-25 | Insertion leaves following blocks unchanged. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-26 | Deletion marks the following boundary and the end of an empty document. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-27 | Moved blocks get an insertion and a deletion without marking retained blocks. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-28 | An edit inside a long multiline paragraph marks only that paragraph. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-29 | CRLF and BOM preserve equivalent content fingerprints. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-30 | Duplicate block occurrences keep ordered identities. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-31 | Many small blocks do not require a quadratic diff table. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-32 | Changed reference definitions mark the block whose rendered link changed. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-33 | Large documents skip change rendering with a quiet status note. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-34 | Lists report individual changed lines, including nested items. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-35 | Reference changes still mark a list whose source text stayed unchanged. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-36 | The current text is not parsed again when it was just rendered. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Keep change tracking responsive. | not applicable: old internals |
| WATCH-37 | The conflict comparison marks only the lines the other side lacks. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-38 | An agent rewrite marks replacement words and a deletion inside a retained paragraph. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-39 | A deleted sentence includes its own final punctuation. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-40 | A paragraph inserted before a rewrite does not spend the word budget on the same pair twice. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-41 | Small audit-style rewrites mark their exact source words across a document. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-42 | A long dissimilar rewrite keeps the block mark and bounds the previous-text excerpt. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-43 | Widely spaced edits in a long paragraph still mark only the changed words. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-44 | Short headings and bullets keep word-level diffs for genuine 1-word edits. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-45 | CJK text diffs cleanly at character granularity. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-46 | Multi-paragraph insertions before a rewrite do not attach bogus previous text to inserted paragraphs. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-47 | Repeated separators do not fracture Patience anchor alignment. | `app/src/main/block-changes.ts` `app/src/shared/anchor-matches.ts` `app/src/main/markdown.ts` `app/src/main/document-session.ts`<br>`app/test/block-changes.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-48 | HEAD uses repository-relative literal paths, including spaces and shell characters. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-49 | Outside a repository and unsaved files are unavailable. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-50 | Git ignores global configuration when reading HEAD. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-51 | Missing git, timed-out reads, and oversized output disable HEAD. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-52 | Partial clone cannot execute core.sshCommand to fetch a missing HEAD blob. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-53 | A bare repository embedded as ordinary tracked files is refused after clone. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-54 | Git receives a minimal environment and mandatory no-fetch hardening. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-55 | Ext transport cannot run its command while reading a missing object. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-56 | Older Git without no-lazy-fetch fails closed. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-57 | Document mount never requests Git status and status inspection never invokes Git. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-58 | Git failures name untracked files, missing HEAD, repository absence and the size limit. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-59 | A tracked file's HEAD version costs one Git process, from any folder of the repository. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Keep change tracking responsive. | not applicable: old internals |
| WATCH-60 | The single read refuses a folder outside the work tree, a file inside the Git folder and a name that is not in HEAD. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-61 | Focus reuses an unchanged HEAD and a slow refresh keeps its last good text. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-62 | WatchGitHead detects real commits, branch switches, worktrees, and cleans up on dispose. | `app/src/main/git-baseline.ts` `app/src/main/git-runner.ts` `app/src/renderer/pane.ts` `app/src/main/document-session.ts`<br>`app/test/git-baseline.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-63 | Detect changes across case and Unicode normalization variants of the file name. | `app/src/main/document-registry.ts` `app/src/main/files.ts` `app/src/main/document-session.ts`<br>`app/test/watch-names.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-64 | An unavailable note skips sibling scans on recheck but follows a later rename. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-65 | Watch events work before first paint and network polling starts after it. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-66 | Wait 80 ms before accepting a newly empty file after a nonempty version. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-67 | Report a single write once across early and settled probes. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-68 | A file written moments ago is not read until it has been quiet. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-69 | An emptied file and a half-written character are left to the settled look. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-70 | An encoding snapshot cannot replace local edits automatically or accept a newer write. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-71 | Rapid rewrites end on the final text and never report a text that was not written. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-72 | A hidden document waits for a streaming writer and a visible one follows it without torn text. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-73 | A followed document follows the file that takes over its name. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-74 | Looking at 50 open documents again costs one stat each and reads only the one that changed. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Keep change tracking responsive. | not applicable: old internals |
| WATCH-75 | A watcher that cannot start or that fails is replaced, and the file is still looked at meanwhile. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-76 | The folder watcher filters unrelated names before hinting and settles for a matching or unknown filename. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-77 | Real watcher events report each completed write exactly once. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-78 | A hidden tab never opens a valid UTF-8 prefix during a 50 ms truncate-and-write pause. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-79 | Registry revalidation waits for a recreated hidden file to settle. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/files.ts`<br>`app/test/watch-order.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-80 | A change that is put back before it was accepted is reported, and the session recovers. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-81 | Accepting a change the disk no longer has hands the renderer the current text. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-82 | A save whose directory sync outlasts the watcher is never reported as an external change. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-83 | A visible note follows the new inode immediately after saving. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-84 | A same-folder rename follows the file without making it dirty. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-85 | A retargeted symlink follows changes in the new target's folder. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-86 | Concurrent auto-reload coalesces a newer external write arriving before smd:edit. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-87 | Backup and dotfile rename targets do not hijack the open document. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-88 | Hidden dirty tab resets conflict when disk reverts to diskText. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-89 | Move resets baseline and gitStatus like Save As. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| WATCH-90 | Report No changes or the current change number and total. Explain unavailable Git comparisons. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| WATCH-91 | Refresh change marks after a 180 ms delay. | `app/src/renderer/pane.ts` | Timed fixture test<br>Blood: No mapped proof | missing |
| WATCH-92 | Move to the next or previous change with Command+Option+Down or Up. Wrap at the ends. | `app/src/shared/commands.ts` `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| WATCH-93 | Count changes above and below the viewport in Read and the split preview. Jump to the nearest one on click. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| WATCH-94 | Switch between Show deleted and Hide deleted to display removed text inline without changing the source. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| WATCH-95 | Start Follow Tail at the bottom in Read. Click Following to stop. When more than 2 px away, offer Jump to latest in place of the lower change count. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: No mapped proof | missing |
| WATCH-96 | Keep at most 96 removal excerpts within 32,768 UTF-16 units in total. Clip each at 4,096 plus an ellipsis without splitting a surrogate pair. | `app/src/main/block-changes.ts` `app/src/main/word-changes.ts` | Fixture test<br>Blood: No mapped proof | missing |
| WATCH-97 | Stop starting word comparisons at 512 word marks and share a 512,000 unit work budget. Retain broader block changes. | `app/src/main/block-changes.ts` `app/src/main/word-changes.ts` | Fixture test<br>Blood: No mapped proof | missing |
| WATCH-98 | Start checking 10 ms after a hint. Allow 25 ms of quiet, space early reports by 100 ms and check again after 80 ms of settling. | `app/src/main/document-session.ts` `app/src/main/files.ts` | Timed fixture test<br>Blood: No mapped proof | missing |
| WATCH-99 | Retry a failed watch with exponential delays up to 30 seconds. Poll every four seconds while following on volumes requiring polling. | `app/src/main/document-session.ts` `app/src/main/files.ts` | Timed fixture test<br>Blood: No mapped proof | missing |
| WATCH-100 | Give individual Git baseline commands a two-second default timeout. | `app/src/main/git-runner.ts` `app/src/main/git-baseline.ts` | Timed fixture test<br>Blood: No mapped proof | missing |

## Review lock

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| LOCK-01 | Require a saved clean tab for Lock for Review. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: `blood/pkg/page/READER.md` | works |
| LOCK-02 | Block text edits while locked. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: `blood/app/proof/review` | works |
| LOCK-03 | Block forced saves over a locked file. Allow explicit recreation after loss and Save As to another path during a conflict. | `app/src/main/document-session.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: `blood/app/proof/review`. Conflict Save As needs a save proof. | partly |
| LOCK-04 | Block task changes. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: `blood/app/proof/review_keys.py` and `blood/app/proof/paths.py` check relayed opens, task refusal, Follow Tail and Tasks. | works |
| LOCK-05 | Keep folding available. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: `blood/app/proof/review_keys.py` opens a disclosure. Source folds require an editor. | missing |
| LOCK-06 | Keep disk updates visible. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: External replacement is covered in the lock evidence table. No new disk change here. | missing |
| LOCK-07 | Retain the current mode on CLI jumps. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: No live CLI relay for line jumps. | missing |
| LOCK-08 | Unlock from the banner. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: `blood/app/proof/follow_save.py` clicks Unlock Tab in the footer. | works |
| LOCK-09 | Unlock from the File menu. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: `blood/app/proof/locked.py` invokes the native menu, checks disabled commands and reopens after close. | works |
| LOCK-10 | Clear the lock on close. | `app/src/main/document-session.ts` `app/src/shared/commands.ts`<br>`app/test/document-session.test.ts` `app/test/open-policy.test.ts` `app/test/watch-session.test.ts` `app/test/writing-discovery.test.ts` | Model/property test<br>Blood: `blood/app/proof/locked.py` invokes the native menu, checks disabled commands and reopens after close. | works |
| LOCK-11 | Review lock refuses unsaved edits, blocks edits and forced saves, and still accepts disk changes. | `app/src/main/document-session.ts` `app/src/main/document-registry.ts` `app/src/main/files.ts` `app/src/renderer/app.ts`<br>`app/test/document-session.test.ts` | Model/property test<br>Blood: External replacement is covered in the lock evidence table. No new disk change here. | missing |
| LOCK-12 | Offer Save As or Recreate when closing a missing review-locked file. | `app/src/main/document-registry.ts` `app/src/main/lifecycle.ts` `app/src/renderer/app.ts`<br>`app/test/missing-files.test.ts` | Model/property test<br>Blood: Recreation needs saving. See the lock evidence table. | missing |
| LOCK-13 | Relayed opens keep the mode of a locked tab. | `app/src/shared/open-policy.ts` `app/src/renderer/app.ts`<br>`app/test/open-policy.test.ts` | Model/property test<br>Blood: `blood/app/proof/review_keys.py` and `blood/app/proof/paths.py` check relayed opens, task refusal, Follow Tail and Tasks. | works |
| LOCK-14 | A locked tab accepts an external atomic replacement without enabling source edits. | `app/src/main/document-session.ts` `app/src/main/files.ts` `app/src/main/document-registry.ts` `app/src/renderer/app.ts`<br>`app/test/watch-session.test.ts` | Model/property test<br>Blood: External replacement is covered in the lock evidence table. No new disk change here. | missing |
| LOCK-15 | Live review commands stay in the palette without mutating review-locked documents. | `app/src/shared/commands.ts` `app/src/renderer/editor-bindings.ts` `app/src/shared/config.ts` `app/src/renderer/app.ts`<br>`app/test/writing-discovery.test.ts` | Model/property test<br>Blood: `blood/app/proof/review_keys.py` and `blood/app/proof/paths.py` check relayed opens, task refusal, Follow Tail and Tasks. | works |
| LOCK-16 | Explain pending image insertion, unsaved changes, stale state and lock failures separately. Direct blocked edits to Unlock. | `app/src/renderer/pane.ts` `app/src/main/document-session.ts` | Interaction test<br>Blood: Pending image and loading states need separate assertions. | missing |
| LOCK-17 | Change Lock for Review to Unlock Tab while locked. Disable mutating commands including undo, redo, replace, save and rename. | `app/src/main/menu.ts` `app/src/main/main.ts` | Interaction test<br>Blood: `blood/app/proof/locked.py` invokes the native menu, checks disabled commands and reopens after close. | works |

## Folder files and Open Quickly

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| OPEN-01 | List only visible Markdown siblings after the document appears. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/renderer/app.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | partly |
| OPEN-02 | Omit the list for untitled, draft and streamed files. | `app/src/main/document-session.ts` `app/src/main/main.ts` `app/src/renderer/app.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-03 | Show at most 300 files around the current file. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-04 | Stop scanning at 20,000 entries. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-05 | Give up after 2 seconds. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-06 | Allow at most two concurrent folder reads. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-07 | Collapse the folder under sidebar tabs. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-08 | Offer a toolbar folder button without a visible sidebar. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-09 | Open a sibling in place after handling edits. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-10 | Keep a pinned source tab intact. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-11 | Open a sibling in a new tab with Command+click, Control+click or middle click. | `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-12 | Return through Back. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-13 | List siblings in the command palette. | `app/src/main/folder-files.ts` `app/src/renderer/folder-files.ts`<br>`app/test/folder-files.test.ts` `app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-14 | Search open tabs immediately. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/READER.md` | works |
| OPEN-15 | Include the last 100 opened files with their times. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-16 | Read tracked and nonignored untracked Markdown paths from Git. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-17 | Limit fallback walks to depth 6 and 20,000 entries. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-18 | Limit Git output to 8 MiB within 10 seconds. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-19 | Cap candidates at 20,000. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-20 | Return up to 200 ranked matches. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-21 | Search Spotlight in Everywhere on Mac. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-22 | Keep the chosen scope for this window session. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-23 | Open in a tab on Enter even with open-in = window. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-24 | Open in the other pane on Command+Enter. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-25 | Focus a matching existing tab. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-26 | Ignore stale search results. | `app/src/main/open-quickly.ts` `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts`<br>`app/test/open-quickly.test.ts` `app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-27 | Undo a folder collapse if saving the preference fails. | `app/src/renderer/app.ts` `app/src/renderer/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-28 | Offer Open Quickly at the end of a truncated folder list. | `app/src/renderer/app.ts` `app/src/renderer/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/product-feel-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-29 | Rank filename matches above path matches. | `app/src/shared/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-30 | Boost open tabs in search results. | `app/src/shared/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-31 | Boost recently opened files. | `app/src/shared/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-32 | Folder files switch in place without losing unsaved text, and can be turned off. | `app/src/main/markdown.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-33 | A folder lists its own Markdown files in Finder order, without hidden files or subfolders. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-34 | A link to a file is listed under its own name. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-35 | A folder that is gone is empty, and a very large one shows the files around the document. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-36 | Wrap Next and Previous in a complete list and start from the insertion point of an unlisted file. | `app/src/shared/folder-files.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-37 | No more than two folders are read at once, however quickly they are asked for. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-38 | An unreachable folder gives up, is not read again while it hangs, and cannot take every thread. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-39 | A slow read is shared whole, and a folder too big to read gives no partial list. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-40 | A document's watcher reports files added and removed beside it, but not hidden ones. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-41 | folder-files is on by default and the config turns it off. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-42 | Invalidating a folder mid-scan triggers a fresh read instead of returning stale results. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-43 | ListFolderFilesDetailed distinguishes ok, empty, too-large, timeout, and error results. | `app/src/shared/folder-files.ts` `app/src/renderer/folder-files.ts` `app/src/main/folder-files.ts` `app/src/main/open-quickly.ts`<br>`app/test/folder-files.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-44 | History validates, sorts, deduplicates and caps opened paths at 100. | `app/src/main/open-history.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-history.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-45 | History is lazy, stores times, filters missing files, follows moves and clears disk. | `app/src/main/open-history.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-history.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-46 | Legacy short recents remain searchable without inventing last-opened times. | `app/src/main/open-history.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-history.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-47 | Retain a history path when checking its availability takes over 150 ms. | `app/src/main/open-history.ts`<br>`app/test/open-history.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-48 | Highlight matched characters while navigating Open Quickly with the keyboard. | `app/src/main/open-quickly.ts`<br>`app/test/open-quickly-dom.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-49 | later: other platform. Deduplicate Windows paths regardless of case and slash direction. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| OPEN-50 | Git lists associated extensions, tracked and untracked files, honoring nested ignores. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-51 | Folder fallback bounds depth and entries and never follows symlinks or hidden/dependency directories. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-52 | Spotlight uses fixed argument arrays, escaped literals, minimal env and filters unsafe locations. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-53 | Index streams cap results and bytes, and cancellation kills the process. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-54 | later: other platform. Fall back to locate on Linux only when plocate is unavailable. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| OPEN-55 | Cancel pending results when the picker closes or the query changes. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-56 | 100k candidate paths are ranked without truncating the input before matching. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-57 | Repo results publish before machine search completes and merged results deduplicate sources. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-58 | Repo queries ignore the absolute parent path for repo files, tabs and recents. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-59 | Indexed candidates support noncontiguous filename queries before ranking. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-60 | Filename matches do not highlight stray letters in parent path, and multi-token queries split highlights cleanly. | `app/src/shared/open-quickly.ts` `app/src/renderer/open-quickly.ts` `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-61 | Open Quickly keeps the active file when opening beside it and focuses existing views. | `app/src/shared/tab-layout.ts` `app/src/main/open-quickly.ts`<br>`app/test/tab-layout.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-62 | later: other platform. Skip machine-wide search on Windows. | `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| OPEN-63 | Refresh the memory-only candidate list on reopening the picker. | `app/src/main/open-quickly.ts`<br>`app/test/open-quickly.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| OPEN-64 | Open each dropped text document unless the editor handled the drop. Skip loose images, explain folder rejection and name unsupported extensions. | `app/src/renderer/app.ts` `app/src/shared/open-policy.ts` | Interaction test<br>Blood: `blood/pkg/page/READER.md` | partly |
| OPEN-65 | Offer Remove from Recents for a missing recent file. Other open failures show the name and reason with OK. | `app/src/main/main.ts` | Interaction test<br>Blood: No mapped proof | missing |
| OPEN-66 | Offer Reveal in Finder when a local link points to a folder or unsupported file. | `app/src/main/main.ts` | Interaction test<br>Blood: No mapped proof | missing |
| OPEN-67 | Limit Open Quickly queries to 256 UTF-16 units. Show Searching while pending, then distinguish no matching files from no matching commands. | `app/src/renderer/ui.ts` `app/src/renderer/app.ts` | Interaction test<br>Blood: No mapped proof | missing |
| OPEN-68 | Stop at the ends of a truncated folder list and distinguish the end notice from a folder with no other Markdown files. | `app/src/renderer/folder-files.ts` `app/src/shared/folder-files.ts` | Interaction test<br>Blood: No mapped proof | missing |
| OPEN-69 | Skip hidden directories, node_modules and app bundles during fallback folder walks. | `app/src/main/open-quickly.ts` | Fixture test<br>Blood: No mapped proof | missing |
| OPEN-70 | Accept local file: URLs for existing Markdown, txt and extensionless files in app arguments. Ignore remote hosts, query strings and fragments. | `app/src/main/open-requests.ts` `app/src/main/files.ts` | Fixture test<br>Blood: No mapped proof | missing |
| OPEN-71 | Launch Open Quickly from the tab search button or pass the sidebar search text into it. | `app/src/renderer/app.ts` `app/src/renderer/index.html` | Interaction test<br>Blood: No mapped proof | missing |
| OPEN-72 | Allow multiple selections in Open for md, markdown, mdown, mkd, mdx and txt. Continue through later selections after an open failure. | `app/src/main/main.ts` | Native interaction test<br>Blood: `blood/pkg/page/READER.md` | partly |
| OPEN-73 | Open Quickly with Command+Shift+O. | `app/src/renderer/app.ts` `app/src/shared/commands.ts` | Interaction test<br>Blood: No mapped proof | missing |
| OPEN-74 | Limit folder change notifications to one every 300 ms even when changes continue. | `app/src/main/main.ts` | Timed fixture test<br>Blood: No mapped proof | missing |
| OPEN-75 | Show just now below a minute, then whole minutes, hours or days since last open. Omit missing times. | `app/src/renderer/ui.ts` `app/src/renderer/open-quickly.ts` `app/src/shared/relative-time.ts` | Interaction test<br>Blood: No mapped proof | missing |
| OPEN-76 | For parent paths longer than 66 UTF-16 units, show the first 30 and last 36 around an ellipsis while preserving match highlights. | `app/src/renderer/ui.ts` `app/src/renderer/open-quickly.ts` `app/src/shared/relative-time.ts` | Interaction test<br>Blood: No mapped proof | missing |
| OPEN-77 | Report a document that fails to become usable within 15 seconds of presentation. | `app/src/main/main.ts` | Timed fixture test<br>Blood: No mapped proof | missing |
| OPEN-78 | Keep the local results on search failure and report a failed open. Hover to select a row and click to open it. | `app/src/renderer/open-quickly.ts` `app/src/renderer/ui.ts` | Interaction test<br>Blood: No mapped proof | missing |
| OPEN-79 | Keep an existing folder list on a failed refresh of the same folder. Clicking its current file dismisses the popover without reopening the document. | `app/src/renderer/folder-files.ts` | Interaction test<br>Blood: No mapped proof | missing |

## Link check

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| LINK-01 | Check file targets offline. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/EDITOR.md` | works |
| LINK-02 | Check local image targets offline. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/proof/links` | works |
| LINK-03 | Check heading fragments. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/proof/links` | works |
| LINK-04 | Jump to the result's source line. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/proof/links` | works |
| LINK-05 | Report incomplete checks. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/links_tests.blood` | partly |
| LINK-06 | Limit input to 262,144 characters. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/proof/link_limits.py` | works |
| LINK-07 | Limit targets to 200. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/links_tests.blood` | works |
| LINK-08 | Limit URLs to 8,192 characters. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/links_tests.blood` | partly |
| LINK-09 | Limit fragment checks to 16 files. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/proof/link_limits.py` | works |
| LINK-10 | Apply a 1,500 ms work budget. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/links_tests.blood` | works |
| LINK-11 | Stop waiting for link results after 2,500 ms. | `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Data-driven test<br>Blood: `blood/app/links_tests.blood` | works |
| LINK-12 | Retire the idle worker after 15 seconds. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts` `app/src/main/local-link-client.ts`<br>`app/test/local-links.test.ts` `app/test/astro-routes.test.ts` | Keep later checks responsive. | not applicable: old internals |
| LINK-13 | Astro routes resolve source collections and pages without executing configuration. | `app/src/main/document-urls.ts` `app/src/shared/url-resolver.ts` `app/src/main/local-links.ts`<br>`app/test/astro-routes.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| LINK-14 | Link check uses the current buffer, exact source lines, Markdown references, and GitHub anchors. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts`<br>`app/test/local-links.test.ts` | Data-driven test<br>Blood: `blood/app/proof/links` | partly |
| LINK-15 | Link check stays within the resolver grant and reports bounded results. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts`<br>`app/test/local-links.test.ts` | Data-driven test<br>Blood: `blood/app/proof/links` | partly |
| LINK-16 | Link check recognizes author IDs and duplicate HTML and Markdown headings. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts`<br>`app/test/local-links.test.ts` | Data-driven test<br>Blood: `blood/app/links_tests.blood` | partly |
| LINK-17 | Fragment collisions use the same document order as Read view. | `app/src/main/local-links.ts` `app/src/shared/link-check-result.ts`<br>`app/test/local-links.test.ts` | Data-driven test<br>Blood: `blood/app/proof/link_limits.py` | works |
| LINK-18 | Disable Check Local Links for unsupported encoding or active stdin streams. Distinguish no broken links, incomplete checks and failed checks. | `app/src/renderer/pane.ts` `app/src/main/main.ts` | Interaction test<br>Blood: `blood/app/proof/link_limits.py` | partly |
| LINK-19 | Filter broken links by target. Show the line and distinguish a missing fragment from a missing or blocked target. Ignore results after a revision or active pane change. | `app/src/renderer/pane.ts` | Interaction test<br>Blood: `blood/app/proof/links` | partly |

## CLI

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| CLI-01 | Print usage to stdout for no arguments, -h or --help. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-02 | Accept export -h and export --help. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-03 | Print the version for -V or --version. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-04 | Return 0 on success. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-05 | Return 1 for operational failures. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-06 | Return 2 for usage errors. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-07 | Write diagnostics to stderr. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-08 | Stop option and stdin recognition at --. Treat a following dash as a filename. Location suffixes still apply. | `app/native/src/cli/mod.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-09 | Resolve relative paths from the caller's directory. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-10 | Open arbitrary UTF-8 text extensions. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-11 | Reject binary files. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-12 | Open extensionless files in Source. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-13 | Open COMMIT_EDITMSG in Source. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-14 | Open batches in argument order. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-15 | Activate the last successful target. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-16 | Continue after a failed target with overall exit 1. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-17 | Bind a missing file to a draft without creating it. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-18 | Reject missing parent folders. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-19 | Prefer existing literal names containing :N or #. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-20 | Open :N in Source using 1-based lines. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-21 | Open #slug in Read. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-22 | Report an unknown heading with exit 1. | `app/native/src/cli/mod.rs` `app/native/src/bin/simplemd.rs`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-23 | Read - as UTF-8 stdin up to 10 MiB. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-24 | Name stdin stdin.md by default. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-25 | Select inert MDX for a --stdin-name ending in .mdx. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-26 | Prompt for a path on saving stdin. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-27 | Open --wait buffers in Source. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-28 | For a successful --wait batch, wait for every accepted document to close. | `app/src/main/cli-open.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-29 | Keep waiters across Save As. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-30 | Keep waiters across window moves. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-31 | Keep waiting on cancelled close. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-32 | Allow several callers to wait on one tab. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-33 | Disconnect only the caller on Ctrl+C with exit 1. | `app/native/src/cli/mod.rs` `app/src/main/cli-open.ts`<br>`app/test/cli.test.ts` `app/test/cli-open.test.ts` `app/test/cli-quit.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-34 | Allow --follow with a single path. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-35 | Stream --follow - into Read. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-36 | Reject --wait together with --follow. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/launch_limits.py` Rejects the pair. Neither option runs alone. | partly |
| CLI-37 | Cap stream input at 1 MiB and keep accepted text on overflow. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-38 | Limit each chunk to 32 KiB. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-39 | Space intermediate renders by 125 ms. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-40 | Allow four concurrent stdin follow streams and ask to close one before starting another. | `app/src/main/cli-server.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-41 | End successfully on EOF or tab closure. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-42 | Exclude active stdin streams from recovery. After EOF make nonempty unsaved text eligible for recovery. | `app/src/main/main.ts` `app/src/main/document-session.ts` `app/src/main/cli-follow.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-43 | Allow saving the completed stream. | `app/native/src/cli/mod.rs` `app/src/main/cli-follow.ts` `app/src/main/render-worker.ts`<br>`app/test/cli-follow.test.ts` `app/test/cli.test.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-44 | Export one input with export FILE --format html -o OUTPUT. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli_export.py` | works |
| CLI-45 | Accept --format pdf. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli_export.py` | works |
| CLI-46 | Accept --output as the long form of -o. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli_export.py` | works |
| CLI-47 | Refuse existing destinations without --force. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli_export.py` | works |
| CLI-48 | Allow --force only on regular outputs. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli_export.py` | works |
| CLI-49 | Never replace the input. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli_export.py` | works |
| CLI-50 | Export without activating a visible tab. | `app/native/src/cli/mod.rs` `app/src/main/export-write.ts`<br>`app/test/cli.test.ts` `app/test/export-write.test.ts` | CLI subprocess test<br>Blood: `blood/app/proof/cli_export.py` | works |
| CLI-51 | Use a per-user Darwin socket under smd-UID independent of TMPDIR. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-52 | Require a 0700 directory. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-53 | Protect state and socket with 0600. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-54 | Authenticate protocol v1 with a random 256-bit secret and request ID. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-55 | Frame JSON with a four-byte big-endian length capped at 1 MiB. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-56 | Transfer stdin separately as declared bytes. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Keep input bytes and completion order intact. | not applicable: old internals |
| CLI-57 | Accept one command per connection. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-58 | Limit pending authentication to 16 clients. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-59 | Limit authenticated clients to 256. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-60 | Expire unauthenticated clients after 20 seconds. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-61 | Allow 15 seconds for launch and connection on Unix. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-62 | Keep live or timed-out endpoints intact. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts` `app/native/src/cli/unix.rs`<br>`app/test/cli.test.ts` `app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-63 | Accept only simplemd://open with an absolute existing regular Markdown path. | `app/src/main/open-path.ts` `app/src/main/open-requests.ts`<br>`app/test/open-path.test.ts` `app/test/cli-open.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-64 | Accept a positive line or a heading separately. | `app/src/main/open-path.ts` `app/src/main/open-requests.ts`<br>`app/test/open-path.test.ts` `app/test/cli-open.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-65 | Reject duplicate or unknown parameters. | `app/src/main/open-path.ts` `app/src/main/open-requests.ts`<br>`app/test/open-path.test.ts` `app/test/cli-open.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-66 | Prevent URL requests from creating or exporting files. | `app/src/main/open-path.ts` `app/src/main/open-requests.ts`<br>`app/test/open-path.test.ts` `app/test/cli-open.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-67 | Choose the first writable directory among /opt/homebrew/bin and /usr/local/bin, then fall back to ~/.local/bin without sudo. | `app/src/main/install-cli.ts`<br>`app/test/cli-link.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-68 | Refuse to replace unrelated links or files. | `app/src/main/install-cli.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-link.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-69 | Pass Alfred's argument as one literal CLI path after --. | `app/integrations/alfred/open-simplemd.sh`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| CLI-70 | Pass Raycast's text argument as one literal CLI path after --. | `app/integrations/raycast/open-simplemd.sh`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| CLI-71 | later: other platform. Register the Linux desktop opener for Markdown. | `app/integrations/linux/simple-md-open` `app/integrations/linux/desktop-entry.mjs`<br>No dedicated test | By hand<br>Blood: Other platform | does not apply |
| CLI-72 | later: other platform. Restrict the Windows named pipe to the current user. | `app/native/src/cli/windows.rs` `app/src/main/cli-protocol.ts`<br>`app/test/windows-cli.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| CLI-73 | later: other platform. Reject remote Windows pipe clients. | `app/native/src/cli/windows.rs` `app/src/main/cli-protocol.ts`<br>`app/test/windows-cli.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| CLI-74 | Limit Mac socket paths to 103 bytes. | `app/native/src/cli/mod.rs` `app/native/src/cli/unix.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-75 | later: other platform. Limit Linux socket paths to 107 bytes. | `app/native/src/cli/mod.rs` `app/native/src/cli/unix.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| CLI-76 | later: other platform. Use an absolute XDG_RUNTIME_DIR or ~/.cache/simplemd-cli on Linux. | `app/native/src/cli/mod.rs` `app/native/src/cli/unix.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| CLI-77 | Limit absolute paths to 32,768 UTF-16 units. | `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-78 | Limit line targets to 1 through 4,294,967,295. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-79 | Limit CLI heading suffixes to 4,096 UTF-8 bytes and decoded URL headings to 4,096 UTF-16 units. Reject NUL and line breaks. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: `blood/app/proof/launch_limits.py` Checks the 4096-byte CLI limit. There is no scheme handler. | partly |
| CLI-80 | Require a stdin name of 1 to 255 UTF-8 bytes without path separators, NUL or line breaks. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-81 | Require a 1 to 128 character ASCII word or hyphen request identifier. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-82 | Reject URL credentials, ports and hash fragments. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-83 | Limit scheme opens to .md, .markdown, .mdown, .mkd and .mdx. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-84 | later: other platform. A broken Windows broker pipe rejects quit draining without an unhandled stream error. | `app/src/main/cli-server.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-broker-failure.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| CLI-85 | Follow delivers Markdown before EOF and completes after the final bytes. | `app/src/main/cli-follow.ts` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-follow.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-86 | Closing the followed document completes the command with stdin still open. | `app/src/main/cli-follow.ts` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-follow.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-87 | Follow coalesces input while a render is pending and keeps only the accepted bytes at the limit. | `app/src/main/cli-follow.ts` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-follow.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-88 | Expose finished stream text for recovery after EOF. Checkpoint later accepted edits. EOF alone does not request a journal write. | `app/src/main/main.ts` `app/src/main/document-session.ts`<br>`app/test/cli-follow.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-89 | Installing again repairs an older SimpleMD link and leaves anything else alone. | `app/src/main/cli-link.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-link.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-90 | CLI errors distinguish missing files, directories, binary and permission failures. | `app/src/main/cli-open.ts` `app/src/main/files.ts` `app/src/main/markdown.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-open.test.ts` | Data-driven test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-91 | CLI heading acceptance uses rendered slugs and rejects unknown headings. | `app/src/main/cli-open.ts` `app/src/main/files.ts` `app/src/main/markdown.ts` `app/src/main/cli-protocol.ts`<br>`app/test/cli-open.test.ts` | Data-driven test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-92 | Successful quit drains normal closed frames while cancellation keeps clients waiting. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-93 | Quit cleanup completes waiters and drains transport before closing it. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-94 | Quit completion queued before acceptance drains in protocol order. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Keep input bytes and completion order intact. | not applicable: old internals |
| CLI-95 | A failed recovery cleanup is reported and quit still shuts everything down. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-96 | A failed CLI drain after recovery cleanup still closes the transport and exits. | `app/src/main/cli-protocol.ts` `app/src/main/cli-server.ts` `app/src/main/cli-runtime.ts`<br>`app/test/cli-quit.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-97 | Validates authentication, version, IDs, paths, commands and stdin lengths. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-98 | URL scheme accepts only decoded absolute open paths and one location. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-99 | Frames survive fragmentation and reject oversize declarations before allocation. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-100 | Wait tokens survive save and Save As, support multiple callers and end at removal. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-101 | Rejects unsafe runtime directories without changing them. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-102 | Rust client waits for close, rejects app failure, and disconnect removes its token. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-103 | later: other platform. Windows URL and CLI paths reject UNC and device names before filesystem access. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| CLI-104 | Runtime uses private user storage and ignores stale PID 1. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-105 | Refused socket is stale even when its state names a live PID. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-106 | A squatted runtime disables only the optional CLI server. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-107 | Count waiting clients toward the authenticated connection limit of 256. Tell excess callers to close a waiting session and retry. | `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-108 | Runtime cleanup removes its empty directory after listener shutdown. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-109 | A live listener is never reclaimed even if the PID is stale. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-110 | later: other platform. Windows quit drains closed replies before stopping the private-pipe broker. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| CLI-111 | CLI runtime ignores an ambient macOS TMPDIR. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-112 | CLI sends a literal dash as a file in singleton and batch opens. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-113 | CLI rejects socket paths longer than the platform limit before bind or connect. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-114 | Native follow sends UTF-8 before EOF and exits when the app closes an idle stream. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-115 | Send the follow flag on a disk open. In 0.5.0 the window does not receive that request on its command listener. | `app/native/src/cli/mod.rs` `app/src/main/main.ts` `app/src/preload.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-116 | Startup includes a slow launcher and invalid state never launches the app. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-117 | later: other platform. Linux cold launch finds the packaged app or names the required fallback. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| CLI-118 | macOS launches once after PID reuse or a busy listener disappears. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-119 | Corrupt state.json recovers when socket is dead and Unix protocol errors send an error frame. | `app/native/src/cli/mod.rs` `app/src/main/cli-protocol.ts` `app/src/main/cli-runtime.ts` `app/src/main/cli-server.ts`<br>`app/test/cli.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-120 | Only the window, document and revision that opened a stream can continue it. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-121 | A stream ends for good when its document leaves the revision it was opened for. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-122 | A stream number is never used twice, also after the worker starts counting again. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Keep streamed output in the right document. | not applicable: old internals |
| CLI-123 | End the old render stream on close or move without interrupting another document. | `app/src/main/stream-owners.ts` `app/src/main/main.ts`<br>`app/test/stream-owners.test.ts` | Data-driven test<br>Blood: No mapped proof | missing |
| CLI-124 | A stream opened without an owner is continued without one. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Keep streamed output in the right document. | not applicable: old internals |
| CLI-125 | A stream opened before its window exists waits for the window that adopts it. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Keep streamed output in the right document. | not applicable: old internals |
| CLI-126 | A prepared stream that no document took is abandoned, and a replaced one cannot be adopted. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Keep streamed output in the right document. | not applicable: old internals |
| CLI-127 | Main names the sending window, the document and its revision for every stream call. | `app/src/main/stream-owners.ts` `app/src/main/main.ts` `app/src/main/cli-protocol.ts`<br>`app/test/stream-owners.test.ts` | Keep streamed output in the right document. | not applicable: old internals |
| CLI-128 | later: other platform. Windows acceptance deadline covers connection and first response, then stops for wait. | `app/native/src/cli/windows.rs` `app/src/main/cli-protocol.ts`<br>`app/test/windows-cli.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| CLI-129 | Accept --format=html, --format=pdf, --output=PATH and --stdin-name=NAME as well as separate values. | `app/native/src/cli/mod.rs` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` and `blood/app/proof/cli_export.py` | works |
| CLI-130 | Reject repeated options, missing values, unknown flags and options for the wrong subcommand with exit 2. | `app/native/src/cli/mod.rs` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` and `blood/app/proof/cli_export.py` | works |
| CLI-131 | Reject mixed stdin and file inputs, stdin export and --stdin-name without stdin. | `app/native/src/cli/mod.rs` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` and `blood/app/proof/cli_export.py` | works |
| CLI-132 | Accept FILE:LINE:COLUMN when neither longer literal path exists. Check both numbers as positive 32-bit unsigned integers and jump to the line only. | `app/native/src/cli/mod.rs` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-133 | Split a missing literal path at its last # before considering a numeric suffix. Reject an empty base or slug. | `app/native/src/cli/mod.rs` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-134 | Keep location parsing after -- for missing literal files. Export takes the literal input path. | `app/native/src/cli/mod.rs` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` and `blood/app/proof/cli_export.py` | works |
| CLI-135 | Reject non-Unicode arguments with exit 2. Report working directory failures with exit 1. | `app/native/src/cli/mod.rs` | CLI subprocess test<br>Blood: `blood/app/proof/cli.py` | works |
| CLI-136 | Accept simplemd://open?path=%2Ftmp%2Fnote.md and the slash form simplemd://open/?path=%2Ftmp%2Fnote.md with optional &line=42 or &heading=my-heading. | `app/src/main/cli-protocol.ts` `app/src/main/main.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-137 | Reject leading zeros, signs and whitespace in URL line numbers. Decode query values before checking the destination. | `app/src/main/cli-protocol.ts` `app/src/main/main.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-138 | Explain refused scheme links once. Suppress repeated warnings until 10 seconds after dismissal. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| CLI-139 | Reject installation from a temporary disk image or translocated app and ask to move it to Applications. | `app/src/main/install-cli.ts` `app/src/main/cli-link.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| CLI-140 | Show the installed path. Offer Copy PATH Line when the fallback directory is missing from PATH. | `app/src/main/install-cli.ts` `app/src/main/cli-link.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| CLI-141 | Ship a bundled command and register an open URL scheme. The old names are Contents/Resources/native/simplemd and simplemd. | `app/package.json` `app/build/native-resources.mjs` | Inspect packaged app<br>Blood: No mapped proof | missing |
| CLI-142 | later: other platform. Reserve --ipc-broker, --runtime-info and --write-state for the Windows transport. | `app/native/src/cli/mod.rs` `app/native/src/cli/windows.rs` | Keep Windows CLI opens private. | not applicable: old internals |
| CLI-143 | Allow 30 seconds for Unix socket reads and 15 seconds for writes during initial communication. Remove the read timeout for waiting. | `app/native/src/cli/unix.rs` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-144 | Reject a dangling symlink as a new draft destination. | `app/src/main/cli-open.ts` | CLI subprocess test<br>Blood: `blood/app/proof/launch_limits.py` | works |
| CLI-145 | When a batch partly fails, return the first error after trying every target and release the batch waiters. | `app/src/main/cli-open.ts` | CLI subprocess test<br>Blood: `blood/app/proof/launch_limits.py` Tries all inputs and returns the first error. No waiters yet. | partly |
| CLI-146 | Show --follow - without activating the window. If the current window has tabs, create a separate one. Keep the stream read-only until it ends. | `app/src/main/main.ts` `app/src/renderer/pane.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-147 | Allow two seconds to finish pending CLI replies at shutdown. Report failure to drain. | `app/src/main/cli-server.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |
| CLI-148 | Suggest the previously active file's folder when saving stdin and mark nonempty ordinary stdin dirty immediately. | `app/src/main/main.ts` `app/src/main/document-session.ts` | CLI subprocess test<br>Blood: No mapped proof | missing |

## Export and print

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| OUT-01 | Export standalone light HTML with reading typography. | `app/src/main/export-job.ts` `app/src/renderer/app.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/pkg/page/READER.md` | works |
| OUT-02 | Use scalar frontmatter lang or language up to 64 UTF-16 units. Use the recognized locale base name or fall back to en. | `app/src/renderer/print-title.ts` `app/src/main/export-job.ts` `app/src/renderer/app.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/export_details.py` | works |
| OUT-03 | Embed supported local picture and srcset candidates. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/picture_choices.py` Embeds the chosen local raster. The exported page has no live source list. | partly |
| OUT-04 | Limit each image to 25 MiB. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/output_words.py` reads PNG data at 25 MiB and checks visible fallback labels and later words above the limit. | works |
| OUT-05 | Limit unique local image bytes to 64 MiB. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/export_details.py` | works |
| OUT-06 | Limit encoded occurrences to 128 MiB. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/image_budget.py` | works |
| OUT-07 | Warn and continue on refused images. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/output_words.py` reads PNG data at 25 MiB and checks visible fallback labels and later words above the limit. | works |
| OUT-08 | Remove local link paths. | `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/inert_documents.py` and `blood/app/proof/html_export.py` inspect all links and sources, forbidden tags, CSP and referrer policy. | works |
| OUT-09 | Block scripts in exported HTML. | `app/src/main/export-job.ts` `app/src/main/export-html.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/inert_documents.py` and `blood/app/proof/html_export.py` inspect all links and sources, forbidden tags, CSP and referrer policy. | works |
| OUT-10 | Suppress referrers. | `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` `app/test/export-job.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/inert_documents.py` and `blood/app/proof/html_export.py` inspect all links and sources, forbidden tags, CSP and referrer policy. | works |
| OUT-11 | Print in a light palette at full page width. | `app/src/main/export-job.ts` `app/src/renderer/app.ts` `app/src/shared/paper-size.ts`<br>`app/test/export-job.test.ts` `app/test/daily-driver-logic.test.ts` | Inspect printed PDF<br>Blood: `blood/app/proof/output_words.py` checks PDF paper and hides metadata. No real printer or link underline check. | partly |
| OUT-12 | Write PDF in a light palette at full page width. | `app/src/main/export-job.ts` `app/src/renderer/app.ts` `app/src/shared/paper-size.ts`<br>`app/test/export-job.test.ts` `app/test/daily-driver-logic.test.ts` | Inspect printed PDF<br>Blood: `blood/app/proof/output_words.py` compares light and dark PDF rasters, checks white paper, text order and page bounds. | works |
| OUT-13 | Abort print or PDF after 2 seconds waiting for images. | `app/src/renderer/app.ts` `app/src/main/export-job.ts`<br>`app/test/export-job.test.ts` `app/test/daily-driver-logic.test.ts` | Timed export test<br>Blood: No browser print window. Native timeout behavior remains open. | missing |
| OUT-14 | Choose Letter automatically for BZ, CA, CL, CO, CR, GT, MX, NI, PA, PH, PR, SV, US and VE and A4 otherwise. | `app/src/main/export-job.ts` `app/src/renderer/app.ts` `app/src/shared/paper-size.ts`<br>`app/test/export-job.test.ts` `app/test/daily-driver-logic.test.ts` | Inspect printed PDF<br>Blood: `blood/app/config_tests.blood` | works |
| OUT-15 | Enable dragging only after the prepared file is complete. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Export interaction test<br>Blood: `blood/app/proof/finished_file.py` Each modal export prepares a fresh file. The private pasteboard test stops before a Finder drop. | partly |
| OUT-16 | Invalidate prepared files after edits. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Export interaction test<br>Blood: `blood/app/proof/finished_file.py` Each modal export prepares a fresh file. The private pasteboard test stops before a Finder drop. | partly |
| OUT-17 | Invalidate on format changes. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Export interaction test<br>Blood: `blood/app/proof/finished_file.py` Each modal export prepares a fresh file. The private pasteboard test stops before a Finder drop. | partly |
| OUT-18 | Refresh on hover or focus after remote policy changes. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Export interaction test<br>Blood: Drag export is absent. Native export uses menu commands. | missing |
| OUT-19 | Retain drag files for 10 minutes. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Timed export test<br>Blood: `blood/app/proof/finished_file.py` | works |
| OUT-20 | Drag only receives a finished file for the right document revision. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Export interaction test<br>Blood: `blood/app/proof/finished_file.py` Each modal export prepares a fresh file. The private pasteboard test stops before a Finder drop. | partly |
| OUT-21 | Temporary exports expire after their retention window. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Timed export test<br>Blood: `blood/app/proof/finished_file.py` | works |
| OUT-22 | Failed or closing exports never become draggable. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Export interaction test<br>Blood: `blood/app/proof/finished_file.py` Each modal export prepares a fresh file. The private pasteboard test stops before a Finder drop. | partly |
| OUT-23 | A remote image preference change invalidates prepared exports and pending renders. | `app/src/main/drag-export.ts` `app/src/main/export-job.ts`<br>`app/test/drag-export.test.ts` | Export interaction test<br>Blood: Offline only. No remote policy switch. | missing |
| OUT-24 | Set the hidden PDF window title to the document title. | `app/src/main/export-job.ts`<br>`app/test/export-job.test.ts` | Inspect printed PDF<br>Blood: `blood/app/proof/export_details.py` | works |
| OUT-25 | Export preserves target permissions and creates files under umask. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Filesystem race test<br>Blood: `blood/app/proof/cli_export.py` | works |
| OUT-26 | Use exclusive creation for no-clobber export on EPERM, ENOTSUP or EXDEV. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Filesystem race test<br>Blood: Requires export file handling and dialog changes. | missing |
| OUT-27 | Existing exports fail before rendering with --force guidance, and force replaces atomically. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Filesystem race test<br>Blood: `blood/app/proof/export_details.py` | works |
| OUT-28 | A writer winning after preflight gets a clear no-clobber error. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Filesystem race test<br>Blood: `blood/app/proof/export_details.py` | works |
| OUT-29 | A save dialog keeps the requested document and revision through the write. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Export interaction test<br>Blood: Requires export file handling and dialog changes. | missing |
| OUT-30 | Export and print retry the requested text after the editor changes. | `app/src/main/export-write.ts` `app/src/main/main.ts` `app/src/main/export-job.ts`<br>`app/test/export-write.test.ts` | Export interaction test<br>Blood: Requires export file handling and dialog changes. | missing |
| OUT-31 | KaTeX font URL replacements embed every format without nested url(). | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Inspect exported HTML and media<br>Blood: No KaTeX runtime. Portable math output still needs proof. | missing |
| OUT-32 | Local images embed exact bytes and decode encoded filenames. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/inert_documents.py` embeds an encoded local filename as fresh PNG pixels. Original bytes and responsive variants differ. | partly |
| OUT-33 | Installed KaTeX CSS embeds all fonts with closed URL delimiters. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Inspect exported HTML and media<br>Blood: No KaTeX runtime. Portable math output still needs proof. | missing |
| OUT-34 | HTML export retains theme fragments and responsive candidates without disk paths. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/picture_choices.py` Embeds the chosen local raster. The exported page has no live source list. | partly |
| OUT-35 | Export embeds canonical aliases once and accounts for unique image bytes. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/export_details.py` Counts aliases once. Repeated occurrences still encode separately. | partly |
| OUT-36 | Export starts at most four physical image reads at once. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Keep image-heavy exports responsive. | not applicable: old internals |
| OUT-37 | Responsive export accepts a public root only at its detected location. | `app/src/main/export-html.ts` `app/src/main/files.ts` `app/src/main/export-job.ts`<br>`app/test/lifecycle-export.test.ts` | Inspect exported HTML and media<br>Blood: Needs responsive picture and project root handling. | missing |
| OUT-38 | In static previews without math, omit KaTeX assets and preserve native notices. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts`<br>`app/test/static-html.test.ts` | Inspect exported HTML and media<br>Blood: Needs native preview notice checks. | missing |
| OUT-39 | Native image assembly embeds granted raster data and replaces unreadable images. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/output_words.py` reads PNG data at 25 MiB and checks visible fallback labels and later words above the limit. | works |
| OUT-40 | Standalone HTML preserves generated content and denies active/remote author content. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` | Inspect exported HTML and media<br>Blood: `blood/app/proof/inert_documents.py` and `blood/app/proof/html_export.py` inspect all links and sources, forbidden tags, CSP and referrer policy. | works |
| OUT-41 | Browser bundle runs with only ECMAScript built-ins and in Apple JavaScriptCore. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` | Keep static output consistent. | not applicable: old internals |
| OUT-42 | Static-assets.ts matches generate-static-assets.ts byte-for-byte. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/main/export-job.ts`<br>`app/test/static-html.test.ts` | Keep static output consistent. | not applicable: old internals |
| OUT-43 | Hide controls, change marks in the margins, the outline rail, metadata and editing panes on paper. Underline links. | `app/src/renderer/style.css` | Inspect printed PDF<br>Blood: `blood/app/proof/output_words.py` checks PDF paper and hides metadata. No real printer or link underline check. | partly |
| OUT-44 | Keep headings with following content and request two lines on either side of a paragraph or code page break. | `app/src/renderer/style.css` | Inspect printed PDF<br>Blood: `blood/app/proof/output_words.py` checks multipage tables, repeated header pixels and code. `blood/pkg/page/print_tests.blood` checks pagination. Long cells and widow control remain open. | partly |
| OUT-45 | Repeat table headers, wrap long cells and code, and allow long tables and code blocks to span pages. | `app/src/renderer/style.css` | Inspect printed PDF<br>Blood: `blood/app/proof/output_words.py` checks multipage tables, repeated header pixels and code. `blood/pkg/page/print_tests.blood` checks pagination. Long cells and widow control remain open. | partly |
| OUT-46 | Keep rows, diagrams and images together where possible. Fit images inside the printable height and width. | `app/src/renderer/style.css` | Inspect printed PDF<br>Blood: `blood/app/proof/output_words.py` checks multipage tables, repeated header pixels and code. `blood/pkg/page/print_tests.blood` checks pagination. Long cells and widow control remain open. | partly |
| OUT-47 | After 300 ms show export or print progress for up to 15 seconds and report job failure. | `app/src/renderer/pane.ts` | Timed fixture test<br>Blood: Needs progress and retry UI. | missing |
| OUT-48 | Offer Try Again and Cancel on export errors with Try Again selected. | `app/src/main/main.ts` | Native interaction test<br>Blood: `blood/app/proof/finished_file.py` Checks both error buttons. The test cancels without a live retry. | partly |
| OUT-49 | Report a print preview that has not finished loading after 15 seconds. | `app/src/main/export-job.ts` | Timed fixture test<br>Blood: No browser print window. Native timeout behavior remains open. | missing |
| OUT-50 | Select light picture sources for print while retaining responsive size conditions. | `app/src/renderer/print-title.ts` `app/src/renderer/app.ts` | Fixture test<br>Blood: `blood/app/proof/picture_choices.py` | works |
| OUT-51 | Insert a print heading for a resolved frontmatter title only when the document lacks an H1. | `app/src/renderer/print-title.ts` `app/src/renderer/app.ts` | Fixture test<br>Blood: `blood/app/proof/output_words.py` reads back a metadata title, an existing H1 and a rejected boolean title. | works |
| OUT-52 | Limit dragged export stems to 120 UTF-16 units, replace forbidden characters with underscores and use Untitled for an empty stem. | `app/src/main/drag-export.ts` | Fixture test<br>Blood: `blood/app/proof/finished_file.py` | works |
| OUT-53 | Choose HTML or PDF from the toolbar and click Export for a save dialog or drag out a prepared file. | `app/src/renderer/pane.ts` `app/src/renderer/index.html` | Interaction test<br>Blood: `blood/app/proof/finished_file.py` Each modal export prepares a fresh file. The private pasteboard test stops before a Finder drop. | partly |
| OUT-54 | Embed KaTeX styles and fonts in desktop HTML exports even for documents without math. | `app/src/main/export-job.ts` | Fixture test<br>Blood: No KaTeX runtime. Portable math output still needs proof. | missing |
| OUT-55 | Print with Command+P and keep the current file active. | `app/src/shared/commands.ts` `app/src/main/main.ts` | Native interaction test<br>Blood: Requires a print panel check without dispatch. | missing |
| OUT-56 | Fit printed images within 9.8 inches for Letter or 10.49 inches for A4. Use A4 when the locale is invalid. | `app/src/shared/paper-size.ts` `app/src/renderer/app.ts` | Fixture test<br>Blood: Needs locale and printable height checks. | missing |
| OUT-57 | Suggest the source folder or Documents for saved exports. Filter by the chosen format and reveal successful exports in Finder. | `app/src/main/main.ts` | Native interaction test<br>Blood: `blood/app/proof/finished_file.py` Checks the suggested name and source folder. Finder and the live save panel remain untested. | partly |

## Quick Look

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| QL-01 | Read only regular files for Finder previews. | `app/native/quicklook/preview/PreviewSource.swift` `app/native/quicklook/RegularFile.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-02 | Truncate at a UTF-8 boundary within 4 MiB and indicate truncation. | `app/native/quicklook/preview/PreviewSource.swift` `app/native/quicklook/RegularFile.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-03 | Detect invalid UTF-8. | `app/native/quicklook/preview/PreviewSource.swift` `app/native/quicklook/RegularFile.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-04 | Render static Markdown without network access. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: `blood/pkg/page/READER.md` | partly |
| QL-05 | Keep MDX inert in Finder. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-06 | Limit output to 8 MiB. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-07 | Use a 1.5 second rendering deadline. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Timed preview test<br>Blood: No mapped proof | missing |
| QL-08 | Fall back to escaped source within 192 KiB. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-09 | Accept local PNG, JPEG, GIF and WebP by detected type. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-10 | Limit individual images to 2 MiB. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-11 | Budget 4 MiB of image data in total. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-12 | Limit decoded images to 16,777,216 pixels in aggregate. | `app/native/quicklook/preview/StaticRenderer.swift` `app/native/quicklook/render-browser.ts`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-13 | Read at most 64 KiB for thumbnails. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` `app/native/quicklook/thumbnail/ThumbnailProvider.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/thumbnail/Tests.swift` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-14 | Draw a Core Text title card. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` `app/native/quicklook/thumbnail/ThumbnailProvider.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/thumbnail/Tests.swift` | Thumbnail comparison<br>Blood: No mapped proof | missing |
| QL-15 | Retain up to 24 excerpt lines. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` `app/native/quicklook/thumbnail/ThumbnailProvider.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/thumbnail/Tests.swift` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-16 | Distinguish code lines in the thumbnail. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` `app/native/quicklook/thumbnail/ThumbnailProvider.swift` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/thumbnail/Tests.swift` | Thumbnail comparison<br>Blood: No mapped proof | missing |
| QL-17 | later: other platform. Render the Windows Explorer preview with the shared static pipeline. | `app/native/windows-preview/src/handler.rs` `app/native/windows-preview/src/content.rs` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/windows-preview.test.ts` | Quick Look fixture test<br>Blood: Other platform | does not apply |
| QL-18 | Preview removes local navigation from Markdown and every author link attribute. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-19 | Duplicate IDs retain suffix collisions and finish within the preview deadline. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-20 | Deep author content is flattened at depth 512 without dropping text. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-21 | Preview CSP and media cannot load local files. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-22 | Theme fragments survive replacement with embedded raster images. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-23 | Preview and thumbnail log interpolation keeps filenames private. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-24 | Static render exceptions return escaped plain-text source. | `app/src/shared/render-browser.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/static-images.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/quicklook-security.test.ts` | Quick Look fixture test<br>Blood: No mapped proof | missing |
| QL-25 | later: other platform. Windows bundle matches Quick Look static HTML on shared fixtures. | `app/native/windows-preview/src/handler.rs` `app/src/shared/render-browser.ts` `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/test/windows-preview.test.ts` | Quick Look fixture test<br>Blood: Other platform | does not apply |
| QL-26 | Reserve 100 ms at the end of the preview deadline when deciding whether to embed more images. | `app/native/quicklook/preview/StaticRenderer.swift`<br>`app/native/quicklook/preview/Tests.swift` | Data-driven test<br>Blood: No mapped proof | missing |
| QL-27 | Register sandboxed preview and thumbnail extensions for net.daringfireball.markdown, public.markdown, com.jonathanreed.simplemd.mdx and com.fluxmarkdown.mdx on macOS 13 or later. | `app/native/quicklook/preview/Info.plist` `app/native/quicklook/thumbnail/Info.plist` `app/native/quicklook/extension.entitlements` | Inspect packaged app<br>Blood: No mapped proof | missing |
| QL-28 | Provide a data-based preview without searchable items. Set the minimum thumbnail dimension to 32. | `app/native/quicklook/preview/Info.plist` `app/native/quicklook/thumbnail/Info.plist` `app/native/quicklook/extension.entitlements` | Inspect packaged app<br>Blood: No mapped proof | missing |
| QL-29 | Show an MD or MDX badge and the first nonempty ATX or Setext heading, falling back to the filename. Limit the title to 180 characters. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` | Fixture test<br>Blood: No mapped proof | missing |
| QL-30 | Skip leading metadata, MDX import and export lines and fence delimiters. Strip list and quote markers from excerpts and keep link labels. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` | Fixture test<br>Blood: No mapped proof | missing |
| QL-31 | Expand tabs to four spaces and limit visible excerpt lines to 512 characters each. | `app/native/quicklook/thumbnail/ThumbnailCard.swift` | Fixture test<br>Blood: No mapped proof | missing |
| QL-32 | later: other platform. Limit Explorer input to 4 MiB. Skip rich preview for truncated text or text over 1,900,000 UTF-8 bytes. | `app/native/windows-preview/src/content.rs` `app/native/windows-preview/src/handler.rs` | Fixture test<br>Blood: Other platform | does not apply |
| QL-33 | later: other platform. Fall back to up to 131,072 literal characters and indicate truncation. Replace invalid UTF-8 and NUL with replacement characters. | `app/native/windows-preview/src/content.rs` `app/native/windows-preview/src/handler.rs` | Fixture test<br>Blood: Other platform | does not apply |

## Vim

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| VIM-01 | Leave Vim off by default. | `app/src/shared/config-schema.ts` `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand<br>Blood: `blood/app/proof/vim-window` | works |
| VIM-02 | Enable modal keys in all three editing modes. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | works |
| VIM-03 | Give normal mode priority over editing keys. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand<br>Blood: `blood/app/proof/vim-window` | works |
| VIM-04 | Preserve Markdown bindings in insert mode. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand<br>Blood: No mapped key sequence | missing |
| VIM-05 | Consume Vim Escape before leaving Zen. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand<br>Blood: No mapped key sequence | missing |
| VIM-06 | Reflect mode changes in editor state. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand<br>Blood: `blood/app/proof/vim-window` | works |
| VIM-07 | Ignore a late Vim load after disabling it. | `app/src/renderer/editor.ts`<br>`app/test/editing-dom.test.ts` `app/test/engine-upgrades-dom.test.ts` | By hand<br>Blood: `blood/app/proof/vim-window` | works |
| VIM-08 | Allow Vim editing commands in normal mode. Prevent unhandled normal-mode keys from triggering ordinary editor edits. Keep Markdown bindings in insert mode. | `app/src/renderer/editor.ts` `app/src/renderer/editor-bindings.ts`<br>`app/test/editing-dom.test.ts` | By hand<br>Blood: `blood/app/proof/vim-window` | partly |
| VIM-09 | Outside insert mode, prevent unused Enter, Backspace, Delete, Tab and Mac Control-character keys from reaching normal editing bindings. Exempt Command, Option and composition events. | `app/src/renderer/editor.ts` | Interaction test<br>Blood: `blood/app/proof/vim-window` | partly |
| VIM-10 | Enter insert mode with i, I, a, A, gi or gI. Open a line with o or O. Escape returns to normal mode. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-11 | Use v for character selection, V for lines and Control+V or Control+Q for a block. Switch ends with o or O and restore the last selection with gv. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-12 | Move by character or line with h, j, k and l, or by wrapped line with gj and gk. Honor numeric counts. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-13 | Move by word with w, e, b and ge or by whitespace-delimited word with W, E, B and gE. Use braces for paragraphs and parentheses for sentences. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-14 | Reach line boundaries with 0, ^ and $. Use g0, g^ and g$ for display lines. Use gg and G for document jumps and % for a matching symbol. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-15 | Move within the screen with H, M and L. Page with Control+F or Control+B, half-page with Control+D or Control+U, and position the cursor row with zt, zz or zb. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: No mapped key sequence | missing |
| VIM-16 | Find or stop before a character with f, F, t and T. Repeat forward with semicolon and backward with comma. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: No mapped key sequence | missing |
| VIM-17 | Combine d, y and c with motions or inner and outer text objects. Support dd, yy and cc on whole lines. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-18 | Paste before or after with P or p. Replace a character with r, enter replace mode with R, delete with x or X and join with J or gJ. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-19 | Indent with > and <, reindent with =, toggle comments with gc, change case with gu, gU or g~ and wrap with gq or gw. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: No mapped key sequence | missing |
| VIM-20 | Undo with u, redo with Control+R and repeat the last edit with a period. Increment and decrement numbers with Control+A and Control+X. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-21 | Set marks with m, jump to marks by line or position, and walk the jump list with Control+O and Control+I. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-22 | Select named registers, record macros with q and replay them with @. Insert register contents with Control+R in insert mode. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-23 | Search with / and ?, repeat with n or N, search the current word with * or # and select matches with gn or gN. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim.py` and `blood/app/proof/vim.tsv` | partly |
| VIM-24 | Use the colon prompt for substitute, global, vglobal, sort, delete, join, normal, undo, redo, yank, put, startinsert and nohlsearch. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: No mapped key sequence | missing |
| VIM-25 | Inspect marks and registers, delete marks, set options and define, remove or clear mode-specific mappings in the Vim command prompt. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: No mapped key sequence | missing |
| VIM-26 | Keep Command+S as the app save command. The bundled Vim :write has no SimpleMD save callback. | `app/src/renderer/editor.ts` `app/bun.lock` | Editor key sequence test<br>Blood: `blood/app/proof/vim-window` | works |

## Spelling

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| SPELL-01 | Check prose by default. | `app/src/shared/config-schema.ts` `app/src/main/main.ts` `app/src/renderer/editor.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: `blood/pkg/page/EDITOR.md` | partly |
| SPELL-02 | Skip code. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: `blood/pkg/session/commands_tests.blood` | works |
| SPELL-03 | Skip frontmatter. | `app/src/renderer/live.ts` `app/src/renderer/editor.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-04 | Skip link addresses. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: `blood/pkg/session/commands_tests.blood` | works |
| SPELL-05 | Skip HTML tags. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: `blood/pkg/session/commands_tests.blood` | works |
| SPELL-06 | Skip JSX syntax. | `app/src/renderer/mdx-syntax.ts` `app/src/renderer/editor.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-07 | Reject stale replacements. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-08 | Reject multiline replacements. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-09 | Isolate each correction in undo history. | `app/src/renderer/spelling.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-10 | Offer corrections for the misspelled word. | `app/src/main/context-menu.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-11 | Show No Spelling Suggestions when there are none. | `app/src/main/context-menu.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-12 | Add a word to the dictionary. | `app/src/main/context-menu.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-13 | The spelling checker reads prose and skips front matter, code and addresses in Source and Live. | `app/src/renderer/spelling.ts`<br>`app/test/editing-dom.test.ts` | By hand<br>Blood: `blood/pkg/session/commands_tests.blood` | partly |
| SPELL-14 | Native templates contain link, image, editor and spelling actions. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-15 | Spelling replacement and undo preserve BOM and mixed line endings. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-16 | One unsafe URL keeps spelling, selection and the other valid URL. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/spelling.ts`<br>`app/test/native-context.test.ts` | By hand<br>Blood: No mapped proof | missing |
| SPELL-17 | Skip code, addresses and HTML tags while checking surrounding prose. Apply the separate frontmatter and MDX exclusions. | `app/src/renderer/spelling.ts` `app/src/renderer/live.ts` `app/src/renderer/mdx-syntax.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: `blood/pkg/session/commands_tests.blood` | partly |
| SPELL-18 | Only the lines on screen are examined. | `app/src/renderer/mdx-syntax.ts` `app/src/renderer/spelling.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/spelling-scope.test.ts` | By hand<br>Blood: `blood/pkg/session/commands_tests.blood` | partly |
| SPELL-19 | Static preview removes remote Markdown and picture candidates across URL spellings. | `app/src/shared/render-browser.ts` `app/src/shared/static-images.ts` `app/src/renderer/spelling.ts`<br>`app/test/static-html.test.ts` | Inspect static preview<br>Blood: No mapped proof | missing |
| SPELL-20 | Events that carry the stored name reach a watcher opened under another spelling. | `app/src/main/document-registry.ts` `app/src/main/files.ts` `app/src/renderer/spelling.ts`<br>`app/test/watch-names.test.ts` | Filesystem watcher test<br>Blood: No mapped proof | missing |

## Updates, default app, login and tray

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| APP-01 | Require a signed packaged release with update metadata for Mac update checks. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-02 | Space automatic checks at least 24 hours apart. A manual check can run sooner. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-03 | Allow manual checks despite disabled automatic checks. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-04 | Time out checks after 60 seconds. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-05 | Offer Restart Now for a prepared update. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-06 | Default to Later. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-07 | Install deferred updates on quit. | `app/src/main/updater.ts` `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` `app/test/updater-behavior.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-08 | Request Mac associations for .md, .markdown, .mdown, .mkd and .mdx. | `app/src/main/default-app.ts` `app/native/default-app/DefaultApp.swift` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-09 | later: other platform. Open Windows Default apps for manual selection. | `app/src/main/default-app.ts` `app/native/default-app/DefaultApp.swift` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand<br>Blood: Other platform | does not apply |
| APP-10 | Leave launch at login off by default. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-11 | Register login launch on request. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-12 | Keep the app resident after the last window closes. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand<br>Blood: `blood/app/proof/launch_window.py` The drive accepts Quit after closing the last window. Background residency needs a normal launch. | partly |
| APP-13 | Open Settings from the tray. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-14 | Quit explicitly with Command+Q. | `app/src/main/main.ts` `app/src/main/login-registration.ts`<br>`app/test/login-registration.test.ts` `app/test/lifecycle.test.ts` | By hand<br>Blood: `blood/app/proof/profile_read.py` | works |
| APP-15 | Limit native recent documents to 12. | `app/src/main/recents.ts` `app/src/main/open-history.ts`<br>`app/test/native-recents.test.ts` `app/test/open-history.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-16 | Clear Open Quickly history with Clear Menu. | `app/src/main/recents.ts` `app/src/main/open-history.ts`<br>`app/test/native-recents.test.ts` `app/test/open-history.test.ts` | By hand<br>Blood: `blood/app/proof/clear_history.py` Clears visible and persisted recent files. Open Quickly needs a separate check. | partly |
| APP-17 | Save pending changes before showing the native Share sheet. | `app/src/main/share.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-18 | Reveal the current file in Finder. | `app/src/main/share.ts` `app/src/main/main.ts`<br>`app/test/files-tabs-dom.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-19 | Migrate legacy settings without caches. | `app/src/main/settings-store.ts` `app/src/main/settings.ts` `app/src/main/main.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: No mapped proof | missing |
| APP-20 | Ignore retired preview and shortcut settings on load. | `app/src/main/settings-store.ts` `app/src/main/settings.ts` `app/src/main/main.ts`<br>`app/test/settings.test.ts` | Disposable profile test<br>Blood: No mapped proof | missing |
| APP-21 | Hide the focused visible window when clicking the tray icon. | `app/src/main/main.ts`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| APP-22 | Reveal the document window on a tray click when hidden. | `app/src/main/main.ts`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| APP-23 | Create a file from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| APP-24 | Open the file picker from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| APP-25 | Select the default editing mode from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| APP-26 | Select appearance from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| APP-27 | Toggle Launch at Login from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| APP-28 | Quit from the tray. | `app/src/main/main.ts`<br>No dedicated test | By hand<br>Blood: No mapped proof | missing |
| APP-29 | Create a document from the welcome screen. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand<br>Blood: `blood/app/proof/welcome.py` | works |
| APP-30 | Open the file dialog from the welcome screen. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand<br>Blood: `blood/app/proof/launch_window.py` | works |
| APP-31 | Show up to five recent Markdown files with parent folder names. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand<br>Blood: `blood/pkg/page/READER.md` | works |
| APP-32 | Append Open Quickly when more than five qualify. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-33 | Show Setting default and disable the welcome offer while registration is pending. | `app/src/renderer/welcome.ts`<br>`app/test/product-feel-dom.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-34 | Remember dismissal of the default app offer. | `app/src/renderer/app.ts` `app/src/renderer/welcome.ts` `app/src/main/main.ts`<br>`app/test/product-feel-dom.test.ts` | Disposable profile test<br>Blood: No mapped proof | missing |
| APP-35 | Default-app results distinguish success, system refusal, unregistered extensions and malformed helper output. | `app/src/main/default-app.ts` `app/src/main/settings-store.ts` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-36 | later: other platform. Windows default-app action opens only the OS settings page. | `app/src/main/default-app.ts` `app/src/main/settings-store.ts` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand<br>Blood: Other platform | does not apply |
| APP-37 | later: other platform. Linux default-app action verifies both registered Markdown types and reports partial changes. | `app/src/main/default-app.ts` `app/src/main/settings-store.ts` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | By hand<br>Blood: Other platform | does not apply |
| APP-38 | On Mac, show the offer only if .md opens elsewhere. Hide it when status is unknown or the offer was dismissed. | `app/src/renderer/welcome.ts` `app/src/main/default-app.ts`<br>`app/test/default-app.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-39 | Hiding the offer is permanent. | `app/src/main/default-app.ts` `app/src/main/settings-store.ts` `app/src/main/main.ts`<br>`app/test/default-app.test.ts` | Disposable profile test<br>Blood: No mapped proof | missing |
| APP-40 | Login display uses actual registration and failed changes report an error. | `app/src/main/login-registration.ts` `app/src/main/main.ts`<br>`app/test/login-registration.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-41 | later: other platform. Linux login query reads the registered entry, including system disables. | `app/src/main/login-registration.ts` `app/src/main/main.ts`<br>`app/test/login-registration.test.ts` | By hand<br>Blood: Other platform | does not apply |
| APP-42 | Recents add, deduplicate, respect OS removals and clear. | `app/src/main/recents.ts` `app/src/main/main.ts`<br>`app/test/native-recents.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-43 | later: other platform. Windows clears only its custom Recent category and keeps New Window. | `app/src/main/recents.ts` `app/src/main/main.ts`<br>`app/test/native-recents.test.ts` | By hand<br>Blood: Other platform | does not apply |
| APP-44 | later: other platform. Clear Menu never invokes Windows global history clearing. | `app/src/main/recents.ts` `app/src/main/main.ts`<br>`app/test/native-recents.test.ts` | By hand<br>Blood: Other platform | does not apply |
| APP-45 | Removing one missing file keeps the other macOS recents in order. | `app/src/main/recents.ts` `app/src/main/main.ts`<br>`app/test/native-recents.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-46 | Show Checking, Up to Date, Downloading, Ready to Install, Preparing to Restart or the error in the update menu. Disable both actions during checks, downloads and installation. | `app/src/shared/update-state.ts` `app/src/main/updater.ts`<br>`app/test/update-install.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-47 | Update staging happens after settlement without resource teardown and failure restores editing. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-48 | Cancelled document settlement never hands off to the installer. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-49 | macOS hands off after cleanup and exits only on the ten-second fallback. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-50 | A handoff that throws after cleanup still exits on the fallback. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-51 | Asynchronous cleanup failure never arms Squirrel and permits another install. | `app/src/main/update-install.ts` `app/src/shared/update-state.ts` `app/src/main/main.ts`<br>`app/test/update-install.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-52 | Updates skip development and unsigned macOS, including manual requests. | `app/src/shared/update-policy.ts` `app/src/main/main.ts`<br>`app/test/update-policy.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-53 | Automatic checks respect preference and persisted daily limit. | `app/src/shared/update-policy.ts` `app/src/main/main.ts`<br>`app/test/update-policy.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-54 | later: other platform. Require publisher metadata for Windows updates. | `app/src/shared/update-policy.ts` `app/src/main/main.ts`<br>`app/test/update-policy.test.ts` | By hand<br>Blood: Other platform | does not apply |
| APP-55 | Packages without app-update.yml skip automatic and manual updates. | `app/src/shared/update-policy.ts` `app/src/main/main.ts`<br>`app/test/update-policy.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-56 | Keep update installation retryable after failed quit or restart attempts. | `app/src/main/updater.ts` `app/src/main/main.ts`<br>`app/test/updater-behavior.test.ts` | By hand<br>Blood: No mapped proof | missing |
| APP-57 | later: other platform. Leave Linux updates to the package manager. | `app/src/shared/update-policy.ts`<br>`app/test/update-policy.test.ts` | Data-driven test<br>Blood: Other platform | does not apply |
| APP-58 | Replace the previous notice. Default to 60 ms per character with a 2.2 second minimum, 5 seconds for actions and a 12 second maximum. | `app/src/renderer/ui.ts` | Timed fixture test<br>Blood: No mapped proof | missing |
| APP-59 | Disambiguate recent filenames with folder suffixes and show the parent path. Disable No Recent Files and Clear Menu when empty. | `app/src/main/menu.ts` `app/src/main/main.ts` `app/src/shared/tab-labels.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-60 | Offer New Window and recent files in the Mac Dock menu. | `app/src/main/menu.ts` `app/src/main/main.ts` `app/src/shared/tab-labels.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-61 | Offer Look Up on selected text on Mac and Share when the document has a path. | `app/src/main/context-menu.ts` `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-62 | With Settings focused, Command+W closes Settings. Allow New, Settings and default app registration and ignore unrelated document commands. | `app/src/shared/commands.ts` `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-63 | Declare a Productivity app for macOS 13 or later with the app icon from resources/icon0.icns. The Mac manifest supplies no separate document icon. | `app/package.json` | Inspect packaged app<br>Blood: No mapped proof | missing |
| APP-64 | Register as Editor at Default rank for the four Markdown and MDX types in QL-27. Also declare mdown and mkd by extension. | `app/package.json` | Inspect packaged app<br>Blood: No mapped proof | missing |
| APP-65 | Import net.daringfireball.markdown as text/markdown for md, markdown, mdown and mkd. Export com.jonathanreed.simplemd.mdx as text/mdx. Both conform to public.plain-text. | `app/package.json` | Inspect packaged app<br>Blood: No mapped proof | missing |
| APP-66 | Start at 860 by 700 with a 420 by 320 minimum. Reuse saved size but drop an off-screen position. | `app/src/main/main.ts` | Native interaction test<br>Blood: `blood/app/proof/window_state.py` Restores valid dimensions. Starts at 900 by 820. Off-screen placement needs a native check. | partly |
| APP-67 | Distinguish repeated crashes from hangs. Default to Wait, offer Reload window and add Save a copy when text is available. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-68 | Show Checking for updates after one second of manual checking. Distinguish downloading, current version, offline and other check failures. | `app/src/main/updater.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-69 | Confirm Restart or Cancel on manual install. If nothing is ready, direct the user to Check for Updates. | `app/src/main/updater.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-70 | Report missing or failed update preparation and stop waiting for Mac staging after 60 seconds. | `app/src/main/updater.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-71 | Keep a login or --background app launch hidden, including the Dock icon on Mac, unless a document was requested. | `app/src/main/main.ts` `app/src/main/open-requests.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-72 | On a second app launch, honor --new-window unless a scheme link is present. Reveal the app if no request was supplied. | `app/src/main/main.ts` `app/src/main/open-requests.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-73 | Show the app name, Jonathan Ray Reed and MIT License in About. | `app/src/main/main.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-74 | Recheck the default app when Settings regains focus. Disable the registration button when already the default. | `app/src/renderer/settings.ts` | Native interaction test<br>Blood: No mapped proof | missing |
| APP-75 | Show the file-drop hint and keyboard shortcuts for Open file and New file on the welcome screen. | `app/src/renderer/index.html` `app/src/renderer/welcome.ts` | Interaction test<br>Blood: `blood/app/proof/welcome.py` | works |
| APP-76 | Send background notices to the last used window only when visible. | `app/src/main/main.ts` | Interaction test<br>Blood: No mapped proof | missing |
| APP-77 | Recheck the default app on return to the welcome screen and 2.5 seconds after a pending request. Check the .md handler to decide whether to show the offer. | `app/src/renderer/welcome.ts` `app/src/main/default-app.ts` `app/native/default-app/DefaultApp.swift` | Timed fixture test<br>Blood: No mapped proof | missing |
| APP-78 | Give Mac default app queries five seconds and registration ten. Report successful extensions and refused types separately. | `app/src/main/default-app.ts` `app/native/default-app/DefaultApp.swift` | Timed fixture test<br>Blood: No mapped proof | missing |
| APP-79 | Include both Quick Look extensions under Contents/PlugIns with the host version and build number. | `app/build/quicklook.mjs` `app/build/quicklook-verify.mjs` | Inspect packaged app<br>Blood: No mapped proof | missing |
| APP-80 | Reload a crashed document window automatically once per minute. Prompt on another crash within that minute. | `app/src/main/main.ts` | Window recovery test<br>Blood: No mapped proof | missing |
| APP-81 | Suspend window shortcuts and numbered tab switching while a modal dialog is open. | `app/src/renderer/app.ts` | Keyboard interaction test<br>Blood: No mapped proof | missing |

## Accessibility

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| A11Y-01 | Keep keyboard focus inside open pickers. | `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` `app/test/open-quickly-dom.test.ts` | By hand<br>Blood: `blood/app/proof/reader_access.py` filters without editing the note. Focus traversal and animation timing remain open. | partly |
| A11Y-02 | Expose the current picker option to assistive technology. | `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` `app/test/open-quickly-dom.test.ts` | By hand<br>Blood: `blood/app/proof/reader_access.py` reads AppKit rows, sorted cells and checkbox names and values before and after accessibility presses. | works |
| A11Y-03 | Return focus after cancelling a picker. | `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` `app/test/open-quickly-dom.test.ts` | By hand<br>Blood: `blood/app/proof/reader_access.py` cancels a filtered picker, types into the editor and verifies the caret. | works |
| A11Y-04 | Show the reading pane focus ring after leaving editing. | `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` `app/test/open-quickly-dom.test.ts` | By hand<br>Blood: Needs visible focus and system contrast checks. | missing |
| A11Y-05 | Respect system Reduce Motion. | `app/src/renderer/motion.ts` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand<br>Blood: `blood/app/outline_tests.blood` checks both reasons to disable the native chrome fade. | works |
| A11Y-06 | Disable animation when ui-motion is off. | `app/src/renderer/motion.ts` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand<br>Blood: `blood/app/outline_tests.blood` checks both reasons to disable the native chrome fade. | works |
| A11Y-07 | Announce removed text on focused deletion marks. | `app/src/renderer/read-change-marks.ts` `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | By hand<br>Blood: Needs native announcement and speech checks. | missing |
| A11Y-08 | Expose table sort direction to assistive technology. | `app/src/renderer/read-change-marks.ts` `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | By hand<br>Blood: `blood/app/proof/reader_access.py` reads AppKit rows, sorted cells and checkbox names and values before and after accessibility presses. | works |
| A11Y-09 | Scroll focused table regions with arrows and Page Up or Page Down. | `app/src/renderer/read-change-marks.ts` `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | By hand<br>Blood: `blood/pkg/page/table_tests.blood` | works |
| A11Y-10 | Activate sortable headers with Enter or Space. | `app/src/renderer/read-change-marks.ts` `app/src/renderer/table-scroll.ts`<br>`app/test/reader-superpowers-dom.test.ts` `app/test/read-interaction-dom.test.ts` | By hand<br>Blood: `blood/app/proof/table_keys.py` | works |
| A11Y-11 | Ignore picker shortcuts during IME composition. | `app/src/renderer/pane.ts` `app/src/renderer/ui.ts` `app/src/renderer/app.ts`<br>`app/test/daily-driver-dom.test.ts` | By hand<br>Blood: Needs real marked text in the picker. | missing |
| A11Y-12 | Keep focus on a toggled checkbox. | `app/src/renderer/pane.ts` `app/src/renderer/reader-focus.ts` `app/src/renderer/app.ts`<br>`app/test/read-interaction-dom.test.ts` | By hand<br>Blood: `blood/app/proof/reader_access.py` checks repeated accessibility presses and state. VoiceOver focus needs a person. | partly |
| A11Y-13 | Name each checkbox with its task text. | `app/src/renderer/pane.ts` `app/src/renderer/reader-focus.ts` `app/src/renderer/app.ts`<br>`app/test/read-interaction-dom.test.ts` | By hand<br>Blood: `blood/app/proof/reader_access.py` reads AppKit rows, sorted cells and checkbox names and values before and after accessibility presses. | works |
| A11Y-14 | Add a table scroll stop only for overflow. | `app/src/renderer/pane.ts` `app/src/renderer/reader-focus.ts` `app/src/renderer/app.ts`<br>`app/test/read-interaction-dom.test.ts` | By hand<br>Blood: `blood/pkg/page/table_tests.blood` | works |
| A11Y-15 | Open keyboard-triggered pickers instantly. | `app/src/renderer/motion.ts` `app/src/renderer/motion.css` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand<br>Blood: `blood/app/proof/reader_access.py` filters without editing the note. Focus traversal and animation timing remain open. | partly |
| A11Y-16 | Animate pointer-opened pickers over 120 ms. | `app/src/renderer/motion.ts` `app/src/renderer/motion.css` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand<br>Blood: Native motion differs. Transition timing and preference changes remain open. | missing |
| A11Y-17 | Dismiss animated panels over 100 ms. | `app/src/renderer/motion.ts` `app/src/renderer/motion.css` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand<br>Blood: Native motion differs. Transition timing and preference changes remain open. | missing |
| A11Y-18 | Animate sidebar and split changes over 200 ms. | `app/src/renderer/motion.ts` `app/src/renderer/motion.css` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand<br>Blood: Native motion differs. Transition timing and preference changes remain open. | missing |
| A11Y-19 | Keep documents intact across changes in system motion preferences. | `app/src/renderer/motion.ts` `app/src/renderer/app.ts`<br>`app/test/motion-dom.test.ts` | By hand<br>Blood: Native motion differs. Transition timing and preference changes remain open. | missing |
| A11Y-20 | Context validation rejects unsafe protocols, traversal and symlink escapes. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/app.ts`<br>`app/test/native-context.test.ts` | By hand<br>Blood: Needs native context and folder alias checks. | missing |
| A11Y-21 | Native context accepts a folder alias within the canonical document grant. | `app/src/shared/native-context.ts` `app/src/main/context-menu.ts` `app/src/main/document-urls.ts` `app/src/renderer/app.ts`<br>`app/test/native-context.test.ts` | By hand<br>Blood: Needs native context and folder alias checks. | missing |
| A11Y-22 | Use native checkboxes and outline selected Settings sections, picker results, active pane controls and the current folder file in forced colors. | `app/src/renderer/settings.css` `app/src/renderer/style.css` `app/src/renderer/motion.css` | Headless picture<br>Blood: Needs visible focus and system contrast checks. | missing |
| A11Y-23 | Increase checkbox border contrast and outline active pane controls and the current file when the system requests more contrast. | `app/src/renderer/settings.css` `app/src/renderer/style.css` `app/src/renderer/motion.css` | Headless picture<br>Blood: Needs visible focus and system contrast checks. | missing |
| A11Y-24 | Cycle Read, Live Preview, Side by side and Source with either pair of arrows. Home and End select Read and Source and move focus. | `app/src/renderer/pane.ts` | Keyboard and accessibility test<br>Blood: No equivalent mode strip or scope button. Keyboard navigation needs a separate check. | missing |
| A11Y-25 | Let typing or Backspace on the Open Quickly scope button resume editing the query. | `app/src/renderer/ui.ts` | Keyboard and accessibility test<br>Blood: No equivalent mode strip or scope button. Keyboard navigation needs a separate check. | missing |
| A11Y-26 | Announce urgent disk conflicts as alerts and routine banners without interrupting speech. | `app/src/renderer/ui.ts` | Keyboard and accessibility test<br>Blood: Needs native announcement and speech checks. | missing |
| A11Y-27 | With subtle motion, move tab indicators and rail markers over 160 ms. Fade control colors over 140 ms and rotate the folder arrow over 150 ms. | `app/src/renderer/motion.css` `app/src/renderer/motion.ts` | Timed fixture test<br>Blood: Native motion differs. Transition timing and preference changes remain open. | missing |

## Security limits

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| SEC-01 | Allow only authorTags in the policy including figure and figcaption. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks inert HTML and MDX with a listener and marker. Full old fixture coverage remains open. | partly |
| SEC-02 | Allow only globalAttrs and the exact perTag additions. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks inert HTML and MDX with a listener and marker. Full old fixture coverage remains open. | partly |
| SEC-03 | Remove author event handlers. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` reads author markup, keeps the real task and rejects injected attributes, media and script output. Native widgets have no author DOM. | works |
| SEC-04 | Remove author style and class. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` reads author markup, keeps the real task and rejects injected attributes, media and script output. Native widgets have no author DOM. | works |
| SEC-05 | Reject customized built-ins. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` reads author markup, keeps the real task and rejects injected attributes, media and script output. Native widgets have no author DOM. | works |
| SEC-06 | Remove author data and ARIA attributes. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` reads author markup, keeps the real task and rejects injected attributes, media and script output. Native widgets have no author DOM. | works |
| SEC-07 | Prevent generated-widget impersonation. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` reads author markup, keeps the real task and rejects injected attributes, media and script output. Native widgets have no author DOM. | works |
| SEC-08 | Prefix author fragment identifiers with user-content-. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: Author fragment rewriting and ID reuse need a navigation proof. | missing |
| SEC-09 | Rewrite ID references consistently. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: Author fragment rewriting and ID reuse need a navigation proof. | missing |
| SEC-10 | Resolve collisions with incrementing suffixes. | `app/src/shared/sanitizer-policy.ts` `app/src/shared/sanitize-static.ts`<br>`app/test/sanitizer.test.ts` `app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: `blood/app/links_tests.blood` checks the exact suffixes of conflicting author and heading names. | works |
| SEC-11 | Validate schemes before and after URL resolution. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks direct schemes, escaped paths, encoded names and local scope. Project resolution remains open. | partly |
| SEC-12 | Allow mailto only for links. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks links, an inert click, the loopback listener, marker and exact embedded images. The native renderer has no webContents or document runtime. | works |
| SEC-13 | Reject explicit file URLs from author content. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks links, an inert click, the loopback listener, marker and exact embedded images. The native renderer has no webContents or document runtime. | works |
| SEC-14 | Reject data URLs. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks links, an inert click, the loopback listener, marker and exact embedded images. The native renderer has no webContents or document runtime. | works |
| SEC-15 | Resolve leading slashes inside the document folder without a project root. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/picture_choices.py` Checks picture containment in the document folder. Project roots and link navigation need separate checks. | partly |
| SEC-16 | Require real paths inside the permitted document, Git or Astro roots. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/picture_choices.py` Checks picture containment in the document folder. Project roots and link navigation need separate checks. | partly |
| SEC-17 | Require regular local image files. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` embeds only the granted image beside a directory, FIFO, missing file and escaped paths. | works |
| SEC-18 | Block remote image requests when remote-images is false. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks links, an inert click, the loopback listener, marker and exact embedded images. The native renderer has no webContents or document runtime. | works |
| SEC-19 | Block remote video requests under the same setting. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` reads author markup, keeps the real task and rejects injected attributes, media and script output. Native widgets have no author DOM. | works |
| SEC-20 | Keep remote navigation links available. | `app/src/shared/url-resolver.ts` `app/src/main/document-urls.ts` `app/src/main/resource-policy.ts`<br>`app/test/url-resolver.test.ts` `app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks links, an inert click, the loopback listener, marker and exact embedded images. The native renderer has no webContents or document runtime. | works |
| SEC-21 | Deny arbitrary navigation from document content. | `app/src/main/main.ts` `app/src/main/resource-policy.ts`<br>`app/test/resource-policy-dom.test.ts` `app/test/security-regressions.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks links, an inert click, the loopback listener, marker and exact embedded images. The native renderer has no webContents or document runtime. | works |
| SEC-22 | Keep document execution isolated from privileged file operations. | `app/src/main/main.ts` `app/src/main/resource-policy.ts`<br>`app/test/resource-policy-dom.test.ts` `app/test/security-regressions.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks links, an inert click, the loopback listener, marker and exact embedded images. The native renderer has no webContents or document runtime. | works |
| SEC-23 | Reject more than 32 spelling suggestions. | `app/src/main/context-menu.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/native-context.test.ts` | Data-driven test<br>Blood: Spellcheck belongs to the other helper. | missing |
| SEC-24 | Reject empty suggestions or suggestions over 256 characters. | `app/src/main/context-menu.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/native-context.test.ts` | Data-driven test<br>Blood: Spellcheck belongs to the other helper. | missing |
| SEC-25 | Reject misspelled words longer than 256 characters. | `app/src/main/context-menu.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/native-context.test.ts` | Data-driven test<br>Blood: Spellcheck belongs to the other helper. | missing |
| SEC-26 | Discard nonfragment context URLs longer than 8,192 characters. | `app/src/main/context-menu.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/native-context.test.ts` | Data-driven test<br>Blood: `blood/app/links_tests.blood` rejects long inventory URLs. Context menus remain open. | partly |
| SEC-27 | Expire cached roots after 2 seconds. | `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: Link cache and file identity need file handling checks. | missing |
| SEC-28 | Limit the root cache to 128 entries. | `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Keep resource lookups current. | not applicable: old internals |
| SEC-29 | Preserve the fragment and requested tab for Astro and file links. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: Link cache and file identity need file handling checks. | missing |
| SEC-30 | A linked alias uses the checked file and keeps its logical name. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: Link cache and file identity need file handling checks. | missing |
| SEC-31 | Focus the same tab regardless of whether the alias or real path opened first. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: Link cache and file identity need file handling checks. | missing |
| SEC-32 | A sibling link from a symlinked folder opens a tab with the same folder spelling. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: Link cache and file identity need file handling checks. | missing |
| SEC-33 | Opening a project link uses current roots even within the render cache lifetime. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: Link cache and file identity need file handling checks. | missing |
| SEC-34 | A link to something that is not a note says so, and LICENSE opens. | `app/src/main/document-registry.ts` `app/src/main/document-session.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/daily-driver-routing.test.ts` | Data-driven test<br>Blood: Link cache and file identity need file handling checks. | missing |
| SEC-35 | Every HTML parser or insertion in app source has an explicit owned path. | `app/src/shared/sanitizer-policy.ts`<br>`app/test/html-sinks.test.ts` | Keep author content inert. | not applicable: old internals |
| SEC-36 | The sink audit catches direct, computed and parser insertions. | `app/src/shared/sanitizer-policy.ts`<br>`app/test/html-sinks.test.ts` | Keep author content inert. | not applicable: old internals |
| SEC-37 | Document text limits count bytes and retain UTF-8 at the boundary. | `app/src/main/ipc-input.ts` `app/src/main/settings-store.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/ipc-input.test.ts` | Data-driven test<br>Blood: File handling and save limits are outside this pass. | missing |
| SEC-38 | Document path arguments require absolute local filenames. | `app/src/main/ipc-input.ts` `app/src/main/settings-store.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/ipc-input.test.ts` | Data-driven test<br>Blood: File handling and save limits are outside this pass. | missing |
| SEC-39 | Image uploads have a bounded size and a short extension. | `app/src/main/ipc-input.ts` `app/src/main/settings-store.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/ipc-input.test.ts` | Data-driven test<br>Blood: File handling and save limits are outside this pass. | missing |
| SEC-40 | Editor settings cannot patch persisted application state. | `app/src/main/ipc-input.ts` `app/src/main/settings-store.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/ipc-input.test.ts` | Data-driven test<br>Blood: `blood/app/proof/window_state.py` | works |
| SEC-41 | Electron checks document and print image requests against local roots and remote settings. | `app/src/shared/sanitizer-policy.ts`<br>`app/test/resource-policy-dom.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks links, an inert click, the loopback listener, marker and exact embedded images. The native renderer has no webContents or document runtime. | works |
| SEC-42 | A desktop image request needs a document scope even inside an open document's folder. | `app/src/main/resource-policy.ts` `app/src/shared/document-resource-url.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/picture_choices.py` Checks picture containment in the document folder. Project roots and link navigation need separate checks. | partly |
| SEC-43 | Removing the project marker immediately removes the broader resource root. | `app/src/main/resource-policy.ts` `app/src/shared/document-resource-url.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/resource-policy.test.ts` | Data-driven test<br>Blood: Link cache and file identity need file handling checks. | missing |
| SEC-44 | Untracked webContents fail closed except for canonical renderer assets and file://localhost is intercepted. | `app/src/main/resource-policy.ts` `app/src/shared/document-resource-url.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/resource-policy.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks links, an inert click, the loopback listener, marker and exact embedded images. The native renderer has no webContents or document runtime. | works |
| SEC-45 | Static author policy matches every sanitizer fixture and all 41 corpus documents' raw HTML. | `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: Browser tree and corpus comparisons require the old renderer. | missing |
| SEC-46 | Policy attributes, inert document constructs and slot-name spoofing match the renderer. | `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks inert HTML and MDX with a listener and marker. Full old fixture coverage remains open. | partly |
| SEC-47 | 4,000 hostile inputs remain inert and match DOMPurify after browser reparse. | `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts` `app/src/shared/markdown-parser.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitize-static.test.ts` | Data-driven test<br>Blood: Browser tree and corpus comparisons require the old renderer. | missing |
| SEC-48 | Author HTML hostile fixtures produce the expected DOM. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitizer.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks inert HTML and MDX with a listener and marker. Full old fixture coverage remains open. | partly |
| SEC-49 | Reused generated IDs recover after an earlier duplicate is removed. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitizer.test.ts` | Data-driven test<br>Blood: Author fragment rewriting and ID reuse need a navigation proof. | missing |
| SEC-50 | Generated nodes retain their policies inside an author wrapper. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitizer.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` reads author markup, keeps the real task and rejects injected attributes, media and script output. Native widgets have no author DOM. | works |
| SEC-51 | MDX lowercase elements share the author policy and expressions remain inert. | `app/src/main/markdown.ts` `app/src/shared/render-core.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/sanitizer.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks inert HTML and MDX with a listener and marker. Full old fixture coverage remains open. | partly |
| SEC-52 | Relative resources and links cannot climb out of their allowed folder. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` embeds only the granted image beside a directory, FIFO, missing file and escaped paths. | works |
| SEC-53 | Export skips missing, unsupported and escaped symlink images. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` embeds only the granted image beside a directory, FIFO, missing file and escaped paths. | works |
| SEC-54 | A nonregular document fails fast without blocking the next read. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: `blood/app/proof/launch_limits.py` | works |
| SEC-55 | Immutable files open read-only and refuse saves without locked temp files. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: File handling and save limits are outside this pass. | missing |
| SEC-56 | Iterative tree validation accepts deep content and rejects cycles. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: Browser tree and corpus comparisons require the old renderer. | missing |
| SEC-57 | 5000 nested JSX elements retain their deepest content. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: MDX depth and range checks belong to the other helper. | missing |
| SEC-58 | Documents and export images enforce their byte limits. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: File handling and save limits are outside this pass. | missing |
| SEC-59 | Metadata copy never propagates immutable BSD flags. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: File handling and save limits are outside this pass. | missing |
| SEC-60 | A FIFO image is skipped without blocking the remaining export. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` embeds only the granted image beside a directory, FIFO, missing file and escaped paths. | works |
| SEC-61 | An author-controlled Astro public symlink cannot grant an outside root. | `app/src/main/files.ts` `app/src/main/export-html.ts` `app/src/shared/url-resolver.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/security-regressions.test.ts` | Data-driven test<br>Blood: `blood/app/proof/project-links` checks a public image and refused escapes. Public symlinks and leading slash fallback remain open. | partly |
| SEC-62 | Validates schemes before and after resolution. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks direct schemes, escaped paths, encoded names and local scope. Project resolution remains open. | partly |
| SEC-63 | Handles Markdown destinations, fragments and reserved filename characters. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks direct schemes, escaped paths, encoded names and local scope. Project resolution remains open. | partly |
| SEC-64 | Parses comma URLs and rejects malformed descriptors. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test<br>Blood: `blood/pkg/page/pictures_tests.blood` | works |
| SEC-65 | Use the Astro public root only for root-relative paths. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test<br>Blood: `blood/app/proof/project-links` checks a public image and refused escapes. Public symlinks and leading slash fallback remain open. | partly |
| SEC-66 | Source ranges move without changing content keys, including frontmatter and MDX. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test<br>Blood: MDX depth and range checks belong to the other helper. | missing |
| SEC-67 | Astro sibling links and images resolve through the real project containment check. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test<br>Blood: `blood/app/proof/project-links` checks a public image and refused escapes. Public symlinks and leading slash fallback remain open. | partly |
| SEC-68 | Remote resource URLs use their parsed protocol and preserve conventional link text. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks direct schemes, escaped paths, encoded names and local scope. Project resolution remains open. | partly |
| SEC-69 | Leading slash cannot inject schemes like /file:/// or /https://. | `app/src/shared/url-resolver.ts` `app/src/main/markdown.ts` `app/src/main/document-urls.ts` `app/src/shared/sanitizer-policy.ts`<br>`app/test/url-resolver.test.ts` | Data-driven test<br>Blood: `blood/app/proof/inert_documents.py` checks direct schemes, escaped paths, encoded names and local scope. Project resolution remains open. | partly |
| SEC-70 | Keep hardened runtime on Mac. Electron declares only allow-jit for the app and inherited entitlements. The rewrite need not request JIT access. | `app/package.json` `app/build/entitlements.mac.plist` `app/build/entitlements.mac.inherit.plist` | Inspect packaged app<br>Blood: Requires a signed release build. | missing |
| SEC-71 | Reject Unix CLI state files over 4,096 bytes or with the wrong owner, mode or file type. | `app/native/src/cli/unix.rs` | Fixture test<br>Blood: File handling and save limits are outside this pass. | missing |
| SEC-72 | Reject stale native context menu requests. Recheck that a local image is still inside its permitted folder before revealing it. | `app/src/main/main.ts` `app/src/main/context-menu.ts` | Fixture test<br>Blood: Needs a stale native menu and file recheck. | missing |

## Performance limits

| ID | Feature | Old code and old tests | Planned check and Blood evidence | State |
| --- | --- | --- | --- | --- |
| PERF-01 | Require cold launch p95 below 800 ms over at least 20 samples. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Measured benchmark<br>Blood: `blood/pkg/page/NUMBERS.md` | partly |
| PERF-02 | Require warm opens of normal files to reach first readable at p95 below 150 ms over at least 20 samples. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Measured benchmark<br>Blood: `blood/pkg/page/NUMBERS.md` | partly |
| PERF-03 | Require a readable first screen through 20 MB at p95 below 200 ms over at least 20 samples. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Measured benchmark<br>Blood: `blood/pkg/page/NUMBERS.md` | partly |
| PERF-04 | Switch to a 100k Read tab at p95 below 50 ms. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Measured benchmark<br>Blood: `blood/pkg/page/NUMBERS.md` | works |
| PERF-05 | Switch to a 100k Live tab at p95 below 50 ms. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Measured benchmark<br>Blood: No mapped proof | missing |
| PERF-06 | Limit 100k typing p95 excess over a matched control to one frame plus 8 ms for at least 40 keys per mode, position and pane count. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Measured benchmark<br>Blood: No mapped proof | missing |
| PERF-07 | Keep settled single-document physical footprint below 200 decimal MB. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Measured benchmark<br>Blood: `blood/pkg/page/NUMBERS.md` | works |
| PERF-08 | Limit average extra memory across four additional medium tabs to 25 MB each. | `docs/specs/perf-harness.md` `app/src/main/perf.ts` `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Measured benchmark<br>Blood: `blood/pkg/page/NUMBERS.md` | partly |
| PERF-09 | Share a 16 MiB cache budget across owners. | `app/src/main/cache-budget.ts` `app/src/main/render-cache.ts`<br>`app/test/byte-cache.test.ts` `app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-10 | Cap render cache entries at 24. | `app/src/main/cache-budget.ts` `app/src/main/render-cache.ts`<br>`app/test/byte-cache.test.ts` `app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-11 | Skip syntax highlighting for a fence above 100,000 UTF-16 units. | `app/src/shared/render-core.ts` `app/src/main/markdown.ts`<br>`app/test/render-highlighting.test.ts` `app/test/block-stream.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-12 | Batch streamed blocks around 64 KiB. | `app/src/shared/render-core.ts`<br>`app/test/render-highlighting.test.ts` `app/test/block-stream.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-13 | Allow about 2,000,000 estimated bytes of retained undo and redo history per tab. Split the budget when both exist and keep each newest event even if oversized. | `app/src/renderer/editor-history.ts`<br>`app/test/editor-history.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-14 | Configure a minimum history depth of 1,000 before the separate tab retention budget applies. | `app/src/renderer/editor-history.ts`<br>`app/test/editor-history.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-15 | Bound initial document mounting work on long generated documents. | `app/src/renderer/pane.ts`<br>`app/test/mount-work-dom.test.ts` `app/test/mount-work-document.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-16 | An unchanged list is a delta of a few numbers and keeps every block object. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-17 | An edit names only the blocks between the kept head and the shifted tail. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-18 | List item ranges move with a shifted tail and a changed range is sent again. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-19 | Reordered, removed and emptied lists apply exactly. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-20 | A delta is refused by a receiver that holds other blocks. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-21 | A resync keeps the HTML the receiver already has and sends the rest. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-22 | Malformed deltas are rejected before they are applied. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-23 | An unchanged render and a one-line edit send a small reply for a large document. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-24 | Applying a single-block delta on 24k blocks avoids rebuilding a full-list key set while preserving uniqueness. | `app/src/shared/block-delta.ts` `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-delta.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-25 | Readable code arrives before highlighting and keyed patches equal a full render. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-26 | A replaced stream cannot return old patches. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-27 | A huge document sends a prefix and bounded block batches before the final oracle. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-28 | Nested fences and MDX child fences receive their final highlight patches. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-29 | Stream completion seeds IncrementalBlocks for large files over STREAM_PREFIX_THRESHOLD. | `app/src/main/block-stream.ts` `app/src/shared/block-update.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/block-stream.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-30 | Cache namespaces share one budget and evict their least recently used values. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-31 | Thread owners reserve against the same cap and shutdown releases their reservations. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-32 | A reservation that can never fit fails without evicting the owner that asked. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-33 | Retained bytes are counted beside the evictable total and released with their owner. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-34 | Eviction follows use order through repeated hits, replacements and releases. | `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/byte-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-35 | Random edit deltas equal a fresh full parse after every edit. | `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/block-delta.ts` `app/src/shared/render-core.ts`<br>`app/test/incremental-blocks.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-36 | A shifted unchanged block retains its identity and sends no HTML. | `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/block-delta.ts` `app/src/shared/render-core.ts`<br>`app/test/incremental-blocks.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-37 | Retained list item source ranges shift with a delta without resending HTML. | `app/src/main/incremental-blocks.ts` `app/src/main/markdown.ts` `app/src/shared/block-delta.ts` `app/src/shared/render-core.ts`<br>`app/test/incremental-blocks.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-38 | The launch document is read and its render dispatched before anything waits. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Keep startup responsive and open the requested file. | not applicable: old internals |
| PERF-39 | Only the first document of a launch is prepared, and only its own open takes it. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Keep startup responsive and open the requested file. | not applicable: old internals |
| PERF-40 | A launch file that cannot be read, or is too large, is left to the ordinary open. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-41 | A render that fails or is never taken is not an unhandled rejection, and can be released. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Keep startup responsive and open the requested file. | not applicable: old internals |
| PERF-42 | The waiting-free read returns what the ordinary read returns. | `app/src/main/launch-prefetch.ts` `app/src/main/files.ts` `app/src/shared/render-core.ts`<br>`app/test/launch-prefetch.test.ts` | Keep startup responsive and open the requested file. | not applicable: old internals |
| PERF-43 | Mounting a render touches the blocks that changed, and a stream costs what it adds. | `app/src/shared/render-core.ts`<br>`app/test/mount-work-dom.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-44 | Rejects page-load-only and different-document launches. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-45 | Rejects driver assertions even if a legacy driver exits successfully. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Keep performance measurements reproducible. | not applicable: old internals |
| PERF-46 | Rejects nonzero exits after a usable mark. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-47 | Requires a stable final memory window and keeps high plateaus eligible. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-48 | Rejects old stable memory, growth, and late process changes. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-49 | Uses nearest-rank percentiles and strict targets without mutating samples. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-50 | Requires a matching arrival and readable marker after the external start. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-51 | Cold-launch stages come from the app's markers and put renderer times on main's clock. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Keep performance measurements reproducible. | not applicable: old internals |
| PERF-52 | Memory diagnostics take the median footprint of each process type and change no gate. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Keep performance measurements reproducible. | not applicable: old internals |
| PERF-53 | Idle diagnostics report wakeups and CPU between the two observations. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-54 | Keeps censored events in the denominator without inventing zero durations. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-55 | Times acknowledgements outside the child and rejects errors after markers. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Keep performance measurements reproducible. | not applicable: old internals |
| PERF-56 | Calibrated typing keeps censoring bounds, requires evidence, and catches added frames. | `app/src/shared/render-core.ts`<br>`app/test/performance.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-57 | Preserves a balanced author wrapper and its source range on disk. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep author markup intact. | not applicable: old internals |
| PERF-58 | Rejects a cached image when a nearer public folder appears. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-59 | Reuses the worker's context for a file at the filesystem root. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-60 | Persists valid entries and checks source, mtime and size. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-61 | Ignores legacy, stale, malformed and invalid block entries. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-62 | Caps the directory in bytes and refuses an oversized entry. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-63 | A write touches one entry and leaves the others byte for byte. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-64 | A second process finds the entry the first one wrote. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-65 | Upgrade discards cached lists without item ranges and persists current ranges. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-66 | Deduplicates shared block urls at top level on disk while returning full RenderedBlock shapes. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-67 | Persists and validates MDX metadata on disk while rejecting malformed mdx payloads. | `app/src/main/render-cache.ts` `app/src/main/document-urls.ts` `app/src/main/markdown.ts` `app/src/shared/render-core.ts`<br>`app/test/render-cache.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-68 | Standalone browser core has no Node imports and renders without Node or a DOM. | `app/src/shared/render-core.ts` `app/src/shared/render-browser.ts` `app/src/main/markdown.ts`<br>`app/test/render-core.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-69 | Stdin MDX mode has no file location or cwd-relative image access. | `app/src/shared/render-core.ts` `app/src/shared/render-browser.ts` `app/src/main/markdown.ts`<br>`app/test/render-core.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-70 | A concurrent plain render cannot disable a pending fragment highlighter. | `app/src/shared/render-core.ts` `app/src/shared/render-browser.ts` `app/src/main/markdown.ts`<br>`app/test/render-core.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-71 | A block with more tokens than a call can take as arguments still renders. | `app/src/shared/render-core.ts` `app/src/shared/render-browser.ts` `app/src/main/markdown.ts`<br>`app/test/render-core.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-72 | Sibling MDX components are mapped with work that grows with their number. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts`<br>`app/test/render-scaling.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-73 | A wide attribute list is scanned once, not once per character of the tag. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts`<br>`app/test/render-scaling.test.ts` | Keep typing and rendering responsive. | not applicable: old internals |
| PERF-74 | Static slots are named after one search of the strings, however many slots there are. | `app/src/shared/mdx-preview.ts` `app/src/shared/mdx-ranges.ts` `app/src/shared/sanitize-static.ts` `app/src/shared/render-core.ts`<br>`app/test/render-scaling.test.ts` | Keep typing and rendering responsive. | not applicable: old internals |
| PERF-75 | Retained blocks are counted while a document is open and released when it closes. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-76 | Blocks shared by two open documents stay retained until both close. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-77 | The highlighted pass renders only the blocks that contain a fence. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-78 | An unchanged render does no block or highlight work and one edit renders one block. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-79 | Rendering the same source again returns the last result without parsing. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-80 | A URL context change during rendering does not memoize old image URLs. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-81 | Streaming patches upgrade retained documents in-place so highlighted fences stay retained. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-82 | Dirty-window fast path handles clean edits, line shifts, duplicate keys, and H1 title updates. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-83 | Dirty-window fast path bails out cleanly on every cross-block hazard and matches a fresh parse. | `app/src/main/cache-budget.ts` `app/src/main/markdown.ts` `app/src/shared/byte-cache.ts` `app/src/shared/render-core.ts`<br>`app/test/render-work.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-84 | Count selected prose without interrupting typing. | `app/src/renderer/prose-counter.ts` `app/src/main/main.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-85 | Return source locations for local link issues. | `app/src/main/local-link-client.ts` `app/src/renderer/pane.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-86 | Keep rendering responsive during slow link checks on stat or directory traversal. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-87 | Stdin MDX mode crosses the worker without a file path. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep streams isolated and preserve accepted text. | not applicable: old internals |
| PERF-88 | A file render does not replace unchanged blocks in an ongoing stdin stream. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep streams isolated and preserve accepted text. | not applicable: old internals |
| PERF-89 | Renders full documents and fragments without blocking the parent event loop. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-90 | Streams a readable prefix before the deferred source and final highlights. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-91 | Stream the first screen even with a heading, frontmatter, paragraph, list, Setext title or reference first. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-92 | Stream completion resynchronizes deltas after an intervening full render. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep edits fast and previews accurate. | not applicable: old internals |
| PERF-93 | Closing a document releases what the worker and main retain for it. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep memory bounded and previews fresh. | not applicable: old internals |
| PERF-94 | One huge list or table renders as a single block in every path. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-95 | A stream is continued only by the window, document and revision that opened it. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep streams isolated and preserve accepted text. | not applicable: old internals |
| PERF-96 | The launch render reaches the worker before the caller yields, and only its adopter continues it. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep startup responsive and open the requested file. | not applicable: old internals |
| PERF-97 | A stream number from before a worker restart does not reach the new worker's stream. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep streams isolated and preserve accepted text. | not applicable: old internals |
| PERF-98 | A stream reports its final blocks only when it runs to the end. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep streams isolated and preserve accepted text. | not applicable: old internals |
| PERF-99 | Fail outstanding renders promptly when the rendering service fails. | `app/src/main/render-client.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-100 | Reject invalid render results without leaving the document waiting. | `app/src/main/render-client.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-101 | MDX range requests return parser positions without rendering. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep typing and rendering responsive. | not applicable: old internals |
| PERF-102 | Preserve all 20,000 expression paragraphs within the render deadline. | `app/src/main/render-client.ts` `app/src/shared/mdx-ranges.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-103 | Clean unexpected exit also rejects requests. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep shutdown and failure handling responsive. | not applicable: old internals |
| PERF-104 | Time out a stalled render after 30 seconds and keep the app usable. | `app/src/main/render-client.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-105 | Disposal rejects queues immediately and resolves only after the worker exits. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Keep shutdown and failure handling responsive. | not applicable: old internals |
| PERF-106 | Keeps one speculative slot and gives queued user requests priority. | `app/src/main/render-worker.ts` `app/src/shared/render-core.ts`<br>`app/test/render-worker.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-107 | List transaction scales from 5k to 20k lines for each line ending. | `app/src/renderer/byte-text.ts` `app/src/renderer/editor-text.ts` `app/src/renderer/source-transaction.ts` `app/src/shared/render-core.ts`<br>`app/test/source-transaction-cost.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-108 | The dense typing fixture is real Markdown and stays out of the gate fixture set. | `app/src/shared/render-core.ts`<br>`app/test/typing-cpu.test.ts` | Keep performance measurements reproducible. | not applicable: old internals |
| PERF-109 | The typing CPU receipt reports microseconds and size-independent Live work for every case. | `app/src/shared/render-core.ts`<br>`app/test/typing-cpu.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-110 | Prose counts parse a revision once and count only nonempty selections. | `app/src/shared/prose-count.ts` `app/src/renderer/folding.ts` `app/src/renderer/reference-context.ts` `app/src/shared/render-core.ts`<br>`app/test/typing-work.test.ts` | Model/property test<br>Blood: No mapped proof | missing |
| PERF-111 | Typing and caret updates schedule no table menu IPC. | `app/src/shared/prose-count.ts` `app/src/renderer/folding.ts` `app/src/renderer/reference-context.ts` `app/src/shared/render-core.ts`<br>`app/test/typing-work.test.ts` | Keep typing and rendering responsive. | not applicable: old internals |
| PERF-112 | Folding schedules no syntax indexing after a keystroke. | `app/src/shared/prose-count.ts` `app/src/renderer/folding.ts` `app/src/renderer/reference-context.ts` `app/src/shared/render-core.ts`<br>`app/test/typing-work.test.ts` | Keep typing and rendering responsive. | not applicable: old internals |
| PERF-113 | Live reference and HTML context scans share one whole-tree walk per keystroke. | `app/src/shared/prose-count.ts` `app/src/renderer/folding.ts` `app/src/renderer/reference-context.ts` `app/src/shared/render-core.ts`<br>`app/test/typing-work.test.ts` | Keep typing and rendering responsive. | not applicable: old internals |

The Mac bindings below combine `app/src/shared/commands.ts`, `app/src/main/menu.ts`, `app/src/renderer/window-keymap.ts`, `app/src/renderer/editor-bindings.ts` and contextual controls. App commands win over conflicting editor defaults. Vim supplies its own modal command language.

## Source index

The names below identify entry points in the old app. Test the linked behavior in Blood. The transport and method names can change.

### Commands

The command definitions in `app/src/shared/commands.ts` feed `app/src/main/menu.ts`. TAB-125 through TAB-128 cover the palette additions and exclusions in `app/src/renderer/pane.ts`.

| Old entry | Check |
| --- | --- |
| `preferences` | CFG-147 |
| `new` | TAB-40 |
| `open-quickly` | OPEN-73 |
| `save` | SAVE-240 |
| `save-as` | SAVE-240 |
| `toggle-review-lock` | LOCK-01 |
| `check-local-links` | LINK-01 |
| `export-pdf` | OUT-12 |
| `export-html` | OUT-01 |
| `print` | OUT-55 |
| `close-tab` | TAB-41 |
| `move-tab-window` | TAB-24 |
| `undo` | SRC-53 |
| `redo` | SRC-53 |
| `find` | FIND-40 |
| `find-next` | FIND-40 |
| `find-previous` | FIND-40 |
| `use-selection-find` | FIND-13 |
| `format-bold` | FMT-14 |
| `format-italic` | FMT-15 |
| `format-strike` | FMT-16 |
| `format-code` | FMT-17 |
| `format-link` | FMT-18 |
| `toggle-zen` | TAB-42 |
| `close-pinned-tab` | TAB-43 |
| `split-panes` | TAB-25 |
| `stack-panes` | TAB-26 |
| `focus-pane` | TAB-27 |
| `next-tab` | TAB-44 |
| `previous-tab` | TAB-45 |
| `last-active-tab` | TAB-28 |
| `mark-seen` | WATCH-03 |
| `next-change` | WATCH-92 |
| `previous-change` | WATCH-92 |
| `follow-tail` | WATCH-06 |
| `open-tasks` | NAV-19 |
| `toggle-edit` | READ-55 |
| `mode-read` | READ-56 |
| `zoom-in` | READ-57 |
| `zoom-out` | READ-58 |
| `zoom-reset` | READ-59 |
| `outline` | NAV-53 |
| `palette` | TAB-138 |
| `toggle-pin-tab` | TAB-46 |
| `toggle-tab-sidebar` | TAB-116 |
| `reveal` | APP-18 |
| `nav-back` | NAV-15 |
| `nav-forward` | NAV-16 |
| `folder-files` | OPEN-08 |
| `next-folder-file` | OPEN-36 |
| `previous-folder-file` | OPEN-36 |
| `mode-live` | READ-60 |
| `mode-split` | READ-61 |
| `mode-source` | READ-62 |
| `toggle-head-changes` | WATCH-19 |
| `open` | TAB-47 |
| `new-tab` | TAB-48 |
| `share` | APP-17 |
| `clear-recents` | APP-16 |
| `spelling` | CFG-58 |
| `vim` | CFG-57 |
| `source-wrap` | CFG-40 |
| `source-line-numbers` | CFG-41 |
| `github-style` | CFG-16 |
| `autosave` | CFG-56 |
| `appearance-system` | CFG-147 |
| `appearance-light` | CFG-147 |
| `appearance-dark` | CFG-147 |
| `check-updates` | APP-03 |
| `install-update` | APP-69 |
| `install-cli` | CLI-67 |
| `quit` | TAB-49 |
| `cut` | TAB-50 |
| `copy` | TAB-51 |
| `paste` | TAB-52 |
| `selectAll` | TAB-53 |
| `about` | TAB-54 |
| `hide` | TAB-55 |
| `hideOthers` | TAB-56 |
| `unhide` | TAB-57 |
| `togglefullscreen` | TAB-58 |
| `toggleDevTools` | TAB-59 |
| `minimize` | TAB-60 |
| `zoom` | TAB-61 |
| `front` | TAB-62 |
| `copy-path` | SAVE-52 |
| `copy-relative-path` | SAVE-53 |
| `duplicate-file` | SAVE-31 |
| `rename-move` | SAVE-32 |
| `reopen-closed-tab` | TAB-22 |
| `default-markdown-app` | APP-08 |
| `find-replace` | FIND-15 |
| `go-to-line` | SRC-08 |
| `block-heading-1` | FMT-19 |
| `block-heading-2` | FMT-20 |
| `block-heading-3` | FMT-21 |
| `block-heading-4` | FMT-22 |
| `block-heading-5` | FMT-23 |
| `block-heading-6` | FMT-24 |
| `block-body` | FMT-25 |
| `block-bullet-list` | FMT-26 |
| `block-number-list` | FMT-27 |
| `block-task-list` | FMT-28 |
| `block-quote` | FMT-29 |
| `block-code-block` | FMT-30 |
| `block-rule` | FMT-31 |
| `block-footnote` | FMT-32 |
| `toggle-task` | FMT-33 |
| `table-row-above` | FMT-34 |
| `table-row-below` | FMT-35 |
| `table-column-left` | FMT-36 |
| `table-column-right` | FMT-37 |
| `table-delete-row` | FMT-38 |
| `table-delete-column` | FMT-39 |
| `table-row-up` | FMT-40 |
| `table-row-down` | FMT-41 |
| `table-align-left` | FMT-42 |
| `table-align-center` | FMT-43 |
| `table-align-right` | FMT-44 |
| `table-align-none` | FMT-45 |
| `table-format` | FMT-46 |
| `table-insert-table` | FMT-47 |
| `insert-image` | CLIP-51 |
| `copy-markdown` | CLIP-23 |
| `copy-html` | CLIP-24 |
| `copy-formatted` | CLIP-25 |
| `paste-markdown` | CLIP-03 |
| `fold` | SRC-09 |
| `unfold` | SRC-12 |
| `fold-all` | SRC-13 |
| `unfold-all` | SRC-14 |
| Tab context menu | TAB-129, TAB-20, TAB-21 |
| Link, image, table and heading menus | CLIP-48, CLIP-20, NAV-24, READ-22, NAV-13, NAV-14 |
| Selection and spelling menus | CLIP-47, APP-61, SPELL-10, SPELL-11, SPELL-12 |
| Tray, Dock and recents | APP-13, APP-21, APP-22, APP-23, APP-24, APP-25, APP-26, APP-27, APP-28, APP-59, APP-60 |

### Window messages

See `app/src/preload.ts`, `app/src/settings-preload.ts`, `app/src/print-preload.ts`, `app/src/main/main.ts` and `app/src/main/settings-window.ts`. The left column pairs each channel with the methods or events it carries.

| Old entry | Check |
| --- | --- |
| `smd:chrome-visible` setChromeVisible | TAB-13 |
| `smd:move-tab` moveTab | TAB-14 |
| `smd:ready` ready | APP-75 |
| `smd:find-read` readFindText | FIND-38 |
| `smd:find-write` writeFindText | FIND-37 |
| `smd:context-request` onContextMenu | SPELL-14 |
| `smd:context-menu` contextMenu | CLIP-47 |
| `smd:layout` onLayout | TAB-114 |
| `smd:navigate` onNavigate | NAV-09 |
| `smd:closed` onClosed | TAB-22 |
| `smd:release-view` releaseView | PERF-93 |
| `smd:activate-tab` activateTab | TAB-109 |
| `smd:pane-mode` paneMode | READ-55 |
| `smd:focus-pane` focusPane | TAB-27 |
| `smd:pin-mounted` pinMounted | TAB-18 |
| `smd:wake` wake | TAB-130 |
| `smd:close-tab` closeTab | TAB-41 |
| `smd:tab-context-menu` tabContextMenu | TAB-129 |
| `smd:doc` onDoc | READ-01 |
| `smd:settings` onSettings | CFG-15 |
| `smd:notice` onNotice | APP-58 |
| `smd:cmd` onCommand | TAB-33 |
| `smd:disk-changed` onDiskChanged | WATCH-01 |
| `smd:follow` onFollow | CLI-35 |
| `smd:transition` onTransition | SAVE-174 |
| `smd:saved` onSaved | SAVE-227 |
| `smd:flush-request` onFlushRequest | SAVE-221 |
| `smd:flush-response` flushResponse | SAVE-221 |
| `smd:dirty` setDirty | TAB-39 |
| `smd:edit` edit | SAVE-03 |
| `smd:editing` editing | SAVE-12 |
| `smd:perf-marker` perfMarker | PERF-50 |
| `smd:document-ready` documentReady | PERF-03 |
| `smd:accept-disk` acceptDisk | SAVE-43 |
| `smd:changes` changes | WATCH-13 |
| `smd:mark-seen` markSeen | WATCH-03 |
| `smd:git-status` gitStatus | WATCH-58 |
| `smd:head-changes` headChanges | WATCH-19 |
| `smd:mdx-ranges` mdxRanges | MDX-01 |
| `smd:next-blocks` nextBlocks | PERF-90 |
| `smd:render-blocks` renderBlocks | READ-01 |
| `smd:render-fragment` renderFragment | LIVE-01 |
| `smd:save` save | SAVE-240 |
| `smd:review-lock` setReviewLocked, onReviewLock | LOCK-01 |
| `smd:save-copy` saveCopy | SAVE-65 |
| `smd:prose-counts` proseCounts | READ-41 |
| `smd:menu-commands` menuCommands | TAB-125 |
| `smd:invoke-menu` invokeMenu | TAB-125 |
| `smd:clipboard-render` renderClipboard | CLIP-24 |
| `smd:check-local-links` checkLocalLinks | LINK-01 |
| `smd:paste-markdown` pasteMarkdown | CLIP-03 |
| `smd:read-image-status` readImageStatus | READ-10 |
| `smd:clipboard-write` writeClipboard | CLIP-49 |
| `smd:pick-image` pickImage | CLIP-51 |
| `smd:drop-image` insertDroppedImage | CLIP-14 |
| `smd:save-image` saveImage | CLIP-12 |
| `smd:prepare-drag-export` prepareDragExport | OUT-15 |
| `smd:start-drag-export` startDragExport | OUT-20 |
| `smd:export-pdf` exportPdf | OUT-12 |
| `smd:export-html` exportHtml | OUT-01 |
| `smd:print` print | OUT-55 |
| `smd:quickly-results` onQuicklyResults | OPEN-20 |
| `smd:quickly-query` quicklyQuery | OPEN-14 |
| `smd:quickly-close` quicklyClose | OPEN-55 |
| `smd:quickly-open` quicklyOpen | OPEN-23 |
| `smd:folder-files` folderFiles | OPEN-01 |
| `smd:folder-changed` onFolderChanged | OPEN-42 |
| `smd:head-changed` onHeadChanged | WATCH-62 |
| `smd:open-dialog` openDialog | OPEN-72 |
| `smd:open-path` openPath | TAB-47 |
| `smd:open-link` openLink | NAV-09 |
| `smd:set-settings` setSettings | CFG-15 |
| `smd:default-app-status` defaultAppStatus | APP-38 |
| `smd:command` command | TAB-33 |
| `smd:hide` hide | TAB-55 |
| `smd:print-doc` onPrintDoc | OUT-11 |
| `smd:print-ready` printReady | OUT-49 |
| `smd:settings-window:action` action | CFG-137 |
| `smd:settings-window:get` get | CFG-21 |
| `smd:settings-window:default-app` isDefaultApp | APP-74 |
| `smd:settings-window:set` set | CFG-15 |
| `smd:settings-window:changed` subscribe | CFG-15 |
| `smd:performance-tracing`  | PERF-50 |
| platform | TAB-124 |
| pathForFile | OPEN-64 |

## Mac shortcuts

| Keys | Action or context |
| --- | --- |
| `Command+,` | Settings |
| `Command+N` | New |
| `Command+Shift+O` | Open Quickly |
| `Command+S` | Save |
| `Command+Shift+S` | Save As |
| `Command+P` | Print |
| `Command+W` | Close Tab |
| `Command+Z` | Undo |
| `Command+Shift+Z` | Redo |
| `Command+F` | Find |
| `Command+G` | Find Next |
| `Command+Shift+G` | Find Previous |
| `Command+Option+E` | Use Selection for Find |
| `Command+B` | Bold |
| `Command+I` | Italic |
| `Command+Shift+X` | Strikethrough |
| `Command+K` | Link |
| `Command+Shift+J` | Zen Mode |
| `Command+Backslash` | Left and Right Panes |
| `Command+Shift+Backslash` | Top and Bottom Panes |
| `Command+Option+Right` | Focus Other Pane |
| `Command+Shift+]` | Next Tab |
| `Command+Shift+[` | Previous Tab |
| `Command+Shift+F6` | Switch to Last Active Tab |
| `Command+Shift+M` | Mark Seen |
| `Command+Option+Down` | Next Change |
| `Command+Option+Up` | Previous Change |
| `Command+E` | Read / Edit |
| `Command+Option+0` | Read |
| `Command+=` | Zoom In |
| `Command+-` | Zoom Out |
| `Command+0` | Actual Size |
| `Command+Option+Shift+O` | Outline |
| `Command+Shift+P` | Command Palette |
| `Control+Command+S` | Show Tab Sidebar |
| `Command+[` | Back |
| `Command+]` | Forward |
| `Command+Option+Shift+Down` | Next File in Folder |
| `Command+Option+Shift+Up` | Previous File in Folder |
| `Command+Option+1` | Live Preview |
| `Command+Option+2` | Side by side |
| `Command+Option+3` | Source |
| `Command+O` | Open |
| `Command+T` | New Tab |
| `Command+Q` | Quit |
| `Command+X` | Cut |
| `Command+C` | Copy |
| `Command+V` | Paste |
| `Command+A` | Select All |
| `Command+H` | Hide SimpleMD |
| `Command+Option+H` | Hide Others |
| `Control+Command+F` | Full Screen |
| `Option+Command+I` | Developer Tools (development only) |
| `Command+M` | Minimize |
| `Command+Shift+T` | Reopen Closed Tab |
| `Command+Option+F` | Find and Replace |
| `Control+G` | Go to Line |
| `Control+Command+1` | Heading 1 |
| `Control+Command+2` | Heading 2 |
| `Control+Command+3` | Heading 3 |
| `Control+Command+4` | Heading 4 |
| `Control+Command+5` | Heading 5 |
| `Control+Command+6` | Heading 6 |
| `Control+Command+0` | Body |
| `Command+L` | Toggle Task |
| Command+1 through Command+8 / Command+9 | Select a tab by position / select the last tab |
| Left / Right / Home / End | Change Settings sections |
| Control+Tab / Control+Shift+Tab | Next / previous tab |
| Delete | Request close on a focused tab in either layout |
| Left / Right, with Shift for 10 px | Resize the sidebar by 1 px normally |
| Home / End | Set the sidebar divider to minimum / maximum |
| Arrows along the split axis / Home | Move a focused divider by 4 percentage points / reset to 50 percent |
| Arrow keys / Home / End | Move among modes / first / last mode |
| Up / Down or Control+P / Control+N | Previous / next picker option |
| Tab / Shift+Tab | Cycle picker controls, including the Open Quickly scope |
| Enter / Space | Change scope on its button |
| Enter / Command+Enter | Open Quickly in a tab / the other pane |
| Command+Shift+C | Copy the selected outline heading link or focused table as TSV |
| Up / Down / Home / End | Move among folder files or rail markers |
| Enter / Space | Activate a rail marker or sort a table header |
| Escape | Dismiss the active picker, preview or popup, cancel drag, return from folder list or leave Zen when unclaimed |
| Enter / Shift+Enter | Next / previous result in the Find field |
| Space | Toggle a focused editable task |
| Enter / Space | View a focused unlinked image |
| Option+Enter | View a linked image instead of following the link |
| Left / Right | Previous / next image in the viewer |
| + or = / - or _ / 0 | Enlarge / shrink / fit an image or diagram |
| Arrows / Page Up / Page Down | Scroll a focused table |
| Tab / Shift+Tab | Next / previous table cell, or indent / outdent a list item or selection |
| Enter / Backspace | Continue or exit a list / delete Markdown markup or a bracket pair |
| Command+/ | Toggle a Markdown or JSX comment |
| Command+Enter | Insert a blank line |
| Option+Up / Down | Move the current lines |
| Shift+Option+Up / Down | Copy the current lines |
| Command+Option+Backslash | Indent the selection |
| Command+Shift+K | Delete the line |
| Control+L | Select the line in the Mac editor keymap when available |
| Option+Shift+M | Toggle Tab focus mode |
| Command+D | Select the next occurrence |
| Command+Shift+L | Select all selection matches |
| F3 / Shift+F3 | Next / previous editor search result |
| Command+U / Command+Shift+U | Undo / redo a selection change |
| Escape | Simplify editor selections or close search when the focused control handles it |
| Arrows / Shift+arrows | Move by character or line / extend selection |
| Control+Left / Right | Move by syntax unit, with Shift to select |
| Option+Left / Right | Move by word, with Shift to select |
| Command+Left / Right or Home / End | Move to a line boundary, with Shift to select |
| Command+Up / Down or Command+Home / End | Move to a document boundary, with Shift to select |
| Control+Up / Down or Page Up / Down | Move by page, with Shift to select |
| Backspace / Delete | Delete backward / forward |
| Option+Backspace / Delete | Delete to the previous / next word boundary |
| Command+Backspace / Delete | Delete to the start / end of the line |
| Control+B / F / P / N | Move left / right / up / down, with Shift to select |
| Control+A / E | Go to line start / end, with Shift to select |
| Control+D / H | Delete forward / backward |
| Control+K | Delete to line end |
| Control+Option+H | Delete the previous word |
| Control+O | Split the line |
| Control+T | Transpose characters |
| Control+V | Page down |
| Enter / Shift+Enter | Next table row in the same column / insert a literal HTML line break |
| Command+click | Follow a Live link or jump between a note and its reference |
| Option+click | View an image in Live |
| Command+click / middle click | Open a folder file in a new tab |
| Control+Shift+A | Toggle block comment in the editor |
| Escape | Return to Vim normal mode before handling Zen |

## Config keys

| Key | Default | Allowed values |
| --- | --- | --- |
| `theme-light` | `editorial-light` | editorial-light, github-light, solarized-light, contrast-light |
| `theme-dark` | `editorial-dark` | editorial-dark, github-dark, solarized-dark, contrast-dark |
| `appearance` | `system` | system, light, dark |
| `reading-style` | `editorial` | editorial, github |
| `reading-font-family` | `Charter` | Nonblank family name up to 160 characters without ASCII controls or DEL |
| `reading-font-size` | `19` | 10 to 40 |
| `reading-line-height` | `1.68` | 1 to 2.5 |
| `content-width` | `58` | 40 to 160 |
| `outline-rail` | `true` | true, false |
| `outline-rail-levels` | `3` | Integers 1 to 6 |
| `image-folder` | `assets` | Relative folder of 1 to 160 characters with no empty, dot or dot-dot components, drive prefix, backslash, ASCII controls or DEL |
| `writing-font-family` | `Charter` | Nonblank family name up to 160 characters without ASCII controls or DEL |
| `writing-font-size` | `19` | 10 to 40 |
| `writing-line-height` | `1.68` | 1 to 2.5 |
| `writing-content-width` | `58` | 40 to 160 |
| `source-wrap` | `true` | true, false |
| `source-line-numbers` | `false` | true, false |
| `code-font-family` | `ui-monospace` | Nonblank family name up to 160 characters without ASCII controls or DEL |
| `code-font-size` | `14` | 10 to 40 |
| `code-line-height` | `1.55` | 1 to 2.5 |
| `code-content-width` | `100` | 40 to 200 |
| `paper-size` | `auto` | auto, a4, letter |
| `mode` | `live` | live, split, source |
| `open-quickly-scope` | `repo` | repo, everywhere |
| `open-in` | `tab` | tab, window |
| `tab-style` | `top` | top, sidebar |
| `sidebar-width` | `180` | Rounded and clamped to 140 to 420 |
| `sidebar-collapsed` | `false` | true, false |
| `folder-files` | `true` | true, false |
| `folder-files-collapsed` | `false` | true, false |
| `ui-motion` | `subtle` | subtle, off |
| `autosave` | `true` | true, false |
| `vim` | `false` | true, false |
| `spellcheck` | `true` | true, false |
| `remote-images` | `true` | true, false |
| `auto-update` | `true` | true, false |
| `launch-at-login` | `false` | true, false |

## Not planned

SimpleMD will not have a vault or file tree, AI features, a WYSIWYG document model, plugins, or publishing integrations.

The roadmap excludes a vault and a file tree. The sibling list reads one folder. The roadmap also says "one file at a time" although 0.5.0 opens multiple tabs and two panes.

## Evidence notes

Code takes precedence for these checks. In `docs/cli.md` the install order omits /opt/homebrew/bin and the instructions suggest removing an old link by hand. CLI-67 and CLI-89 follow the installer. The same guide excludes unsaved follow text from recovery even after EOF. CLI-42 and CLI-88 distinguish eligibility after EOF from the next checkpoint. CLI-132 covers an undocumented column suffix. The performance spec describes a switch to Source above the Live limit. LIVE-02 keeps the selected mode and turns off rendering.

For disk --follow, the app sends smd:command while the window listens on smd:cmd. CLI-115 covers the request. WATCH-06 and WATCH-95 cover the working Follow Tail control. The app defines wheel behavior for scrolling and keys for zoom. No custom pinch zoom binding appears in the renderer.

Vim checks use the default keymap and Ex commands in @replit/codemirror-vim-core 0.1.0 through @replit/codemirror-vim 6.4.0, pinned in `app/bun.lock`. These are source checks. Verify host shortcut precedence in the window.

The source review sampled IDs 01 through 03 in each area plus CFG-114 and VIM-08. Six behavior statements needed correction. LIVE-02, FMT-03, CLIP-02, LOCK-03, OUT-02 and VIM-08 now describe the exceptions. Other edits narrow wording, improve citations or change the planned proof.

The native README calls the CLI a later milestone. The Rust parser implements it, including a disk path for --follow as well as stdin. The application README says table commands never realign tables. Format Table is an explicit exception. The 20 MB first-screen target is separate from the 64 MiB read limit.

Coverage includes the harnesses and their supporting inputs. For licenses, manifests and reports the ID identifies the corpus they support. These files make no assertions of their own.

## Test coverage

| Old test file | IDs |
| --- | --- |
| `app/test/app-chrome.test.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-63, TAB-64 |
| `app/test/astro-routes.test.ts` | LINK-01, LINK-02, LINK-03, LINK-04, LINK-05, LINK-06, LINK-07, LINK-08, LINK-09, LINK-10, LINK-11, LINK-12, LINK-13 |
| `app/test/background-change-dom.test.ts` | WATCH-01, WATCH-02, WATCH-03, WATCH-04, WATCH-05, WATCH-06, WATCH-07, WATCH-08, WATCH-24 |
| `app/test/block-changes.test.ts` | WATCH-09, WATCH-10, WATCH-11, WATCH-12, WATCH-13, WATCH-14, WATCH-15, WATCH-16, WATCH-17, WATCH-18, WATCH-25, WATCH-26, WATCH-27, WATCH-28, MDX-12, WATCH-29, WATCH-30, WATCH-31, WATCH-32, WATCH-33, WATCH-34, WATCH-35, WATCH-36, WATCH-37, WATCH-38, WATCH-39, WATCH-40, WATCH-41, WATCH-42, WATCH-43, WATCH-44, WATCH-45, WATCH-46, WATCH-47 |
| `app/test/block-delta.test.ts` | PERF-16, PERF-17, PERF-18, PERF-19, PERF-20, PERF-21, PERF-22, PERF-23, PERF-24 |
| `app/test/block-stream.test.ts` | PERF-11, PERF-12, PERF-25, PERF-26, PERF-27, PERF-28, PERF-29 |
| `app/test/bundle-production.test.ts` | MDX-11 |
| `app/test/busy-file.test.ts` | SAVE-54, SAVE-55 |
| `app/test/byte-cache.test.ts` | PERF-09, PERF-10, PERF-30, PERF-31, PERF-32, PERF-33, PERF-34 |
| `app/test/byte-text.test.ts` | SAVE-01, SAVE-02, SAVE-03, SAVE-04, SAVE-05, SAVE-06, SAVE-07, SAVE-08, SAVE-09, SAVE-10, SAVE-11, SAVE-56, SAVE-57, SAVE-58, SAVE-59, SAVE-60 |
| `app/test/cli-broker-failure.test.ts` | CLI-51, CLI-52, CLI-53, CLI-54, CLI-55, CLI-56, CLI-57, CLI-58, CLI-59, CLI-60, CLI-61, CLI-62, CLI-84 |
| `app/test/cli-follow.test.ts` | CLI-34, CLI-35, CLI-36, CLI-37, CLI-38, CLI-39, CLI-40, CLI-41, CLI-42, CLI-43, CLI-85, CLI-86, CLI-87, CLI-88 |
| `app/test/cli-link.test.ts` | CLI-67, CLI-68, CLI-89 |
| `app/test/cli-open.test.ts` | CLI-01, CLI-02, CLI-03, CLI-04, CLI-05, CLI-06, CLI-07, CLI-08, CLI-09, CLI-10, CLI-11, CLI-12, CLI-13, CLI-14, CLI-15, CLI-16, CLI-17, CLI-18, CLI-19, CLI-20, CLI-21, CLI-22, CLI-23, CLI-24, CLI-25, CLI-26, CLI-27, CLI-28, CLI-29, CLI-30, CLI-31, CLI-32, CLI-33, CLI-63, CLI-64, CLI-65, CLI-66, CLI-90, CLI-91 |
| `app/test/cli-quit.test.ts` | CLI-23, CLI-24, CLI-25, CLI-26, CLI-27, CLI-28, CLI-29, CLI-30, CLI-31, CLI-32, CLI-33, CLI-92, CLI-93, CLI-94, CLI-95, CLI-96 |
| `app/test/cli.test.ts` | CLI-01, CLI-02, CLI-03, CLI-04, CLI-05, CLI-06, CLI-07, CLI-08, CLI-09, CLI-10, CLI-11, CLI-12, CLI-13, CLI-14, CLI-15, CLI-16, CLI-17, CLI-18, CLI-19, CLI-20, CLI-21, CLI-22, CLI-23, CLI-24, CLI-25, CLI-26, CLI-27, CLI-28, CLI-29, CLI-30, CLI-31, CLI-32, CLI-33, CLI-34, CLI-35, CLI-36, CLI-37, CLI-38, CLI-39, CLI-40, CLI-41, CLI-42, CLI-43, CLI-44, CLI-45, CLI-46, CLI-47, CLI-48, CLI-49, CLI-50, CLI-51, CLI-52, CLI-53, CLI-54, CLI-55, CLI-56, CLI-57, CLI-58, CLI-59, CLI-60, CLI-61, CLI-62, CLI-74, CLI-75, CLI-76, CLI-77, CLI-78, CLI-79, CLI-80, CLI-81, CLI-82, CLI-83, CLI-97, CLI-98, CLI-99, CLI-100, CLI-101, CLI-102, CLI-103, CLI-104, CLI-105, CLI-106, CLI-107, CLI-108, CLI-109, CLI-110, CLI-111, CLI-112, CLI-113, CLI-114, CLI-115, CLI-116, CLI-117, CLI-118, CLI-119 |
| `app/test/concurrent-files.test.ts` | SAVE-61, SAVE-62, SAVE-63, SAVE-64 |
| `app/test/config.test.ts` | CFG-01, CFG-02, CFG-03, CFG-04, CFG-05, CFG-06, CFG-07, CFG-08, CFG-09, CFG-10, CFG-11, CFG-12, CFG-13, CFG-14, CFG-25, CFG-26, CFG-27, CFG-28, CFG-29, CFG-30, CFG-31, CFG-32, CFG-33, CFG-34, CFG-35, CFG-36, CFG-37, CFG-38, CFG-39, CFG-40, CFG-41, CFG-42, CFG-43, CFG-44, CFG-45, CFG-46, CFG-47, CFG-48, CFG-49, CFG-50, CFG-51, CFG-52, CFG-53, CFG-54, CFG-55, CFG-56, CFG-57, CFG-58, CFG-59, CFG-60, CFG-61, CFG-62, CFG-63, CFG-64, CFG-65, CFG-66, CFG-67, CFG-68, CFG-69, CFG-70, CFG-71, CFG-72, CFG-73, CFG-74, CFG-75, CFG-76, CFG-77, CFG-78, CFG-79, CFG-80, CFG-81, CFG-82, CFG-83 |
| `app/test/conflict-copy.test.ts` | SAVE-65 |
| `app/test/corpus.test.ts` | GH-08, GH-10, GH-11 |
| `app/test/corpus/.gitignore` | GH-08 |
| `app/test/corpus/ATTRIBUTION.md` | GH-08 |
| `app/test/corpus/M2-REPORT.md` | GH-08 |
| `app/test/corpus/README.md` | GH-08 |
| `app/test/corpus/REPORT.md` | GH-08 |
| `app/test/corpus/browser.ts` | GH-08 |
| `app/test/corpus/dom-driver.cjs` | GH-08 |
| `app/test/corpus/licenses/KaTeX-KaTeX-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/appwrite-appwrite-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/axios-axios-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/cli-cli-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/d2l-ai-d2l-en-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/denoland-deno-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/electron-electron-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/eslint-eslint-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/expressjs-express-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/facebook-react-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/fastify-fastify-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/github-docs-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/jqlang-jq-COPYING.txt` | GH-08 |
| `app/test/corpus/licenses/lodash-lodash-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/mdx-js-mdx-license.txt` | GH-08 |
| `app/test/corpus/licenses/mermaid-js-mermaid-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/microsoft-TypeScript-LICENSE.txt.txt` | GH-08 |
| `app/test/corpus/licenses/microsoft-vscode-LICENSE.txt.txt` | GH-08 |
| `app/test/corpus/licenses/nodejs-node-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/oven-sh-bun-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/pnpm-pnpm-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/prettier-prettier-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/prisma-prisma-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/remarkjs-remark-license.txt` | GH-08 |
| `app/test/corpus/licenses/rollup-rollup-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/rust-lang-rust-LICENSE-APACHE.txt` | GH-08 |
| `app/test/corpus/licenses/rust-lang-rust-LICENSE-MIT.txt` | GH-08 |
| `app/test/corpus/licenses/sbarex-QLMarkdown-LICENSE.txt.txt` | GH-08 |
| `app/test/corpus/licenses/shadcn-ui-ui-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/supabase-supabase-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/sveltejs-svelte-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/licenses/tailwindlabs-tailwindcss-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/typst-typst-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/vitejs-vite-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/vuejs-core-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/webpack-webpack-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/withastro-astro-LICENSE.txt` | GH-08 |
| `app/test/corpus/licenses/yarnpkg-berry-LICENSE.md.txt` | GH-08 |
| `app/test/corpus/m2-worker-medium.json` | GH-08 |
| `app/test/corpus/manifest.json` | GH-08 |
| `app/test/corpus/normalize.ts` | GH-08 |
| `app/test/corpus/receipts.json` | GH-08 |
| `app/test/corpus/refresh.ts` | GH-08 |
| `app/test/corpus/snapshots/01-facebook-react-readme.html` | GH-08 |
| `app/test/corpus/snapshots/01-facebook-react-readme.md` | GH-08 |
| `app/test/corpus/snapshots/02-microsoft-vscode-readme.html` | GH-08 |
| `app/test/corpus/snapshots/02-microsoft-vscode-readme.md` | GH-08 |
| `app/test/corpus/snapshots/03-microsoft-TypeScript-readme.html` | GH-08 |
| `app/test/corpus/snapshots/03-microsoft-TypeScript-readme.md` | GH-08 |
| `app/test/corpus/snapshots/04-rust-lang-rust-readme.html` | GH-08 |
| `app/test/corpus/snapshots/04-rust-lang-rust-readme.md` | GH-08 |
| `app/test/corpus/snapshots/05-sbarex-qlmarkdown-test1.html` | GH-08 |
| `app/test/corpus/snapshots/05-sbarex-qlmarkdown-test1.md` | GH-08 |
| `app/test/corpus/snapshots/06-nodejs-node-readme.html` | GH-08 |
| `app/test/corpus/snapshots/06-nodejs-node-readme.md` | GH-08 |
| `app/test/corpus/snapshots/07-denoland-deno-readme.html` | GH-08 |
| `app/test/corpus/snapshots/07-denoland-deno-readme.md` | GH-08 |
| `app/test/corpus/snapshots/08-oven-sh-bun-readme.html` | GH-08 |
| `app/test/corpus/snapshots/08-oven-sh-bun-readme.md` | GH-08 |
| `app/test/corpus/snapshots/09-sveltejs-svelte-readme.html` | GH-08 |
| `app/test/corpus/snapshots/09-sveltejs-svelte-readme.md` | GH-08 |
| `app/test/corpus/snapshots/10-vuejs-core-readme.html` | GH-08 |
| `app/test/corpus/snapshots/10-vuejs-core-readme.md` | GH-08 |
| `app/test/corpus/snapshots/11-vitejs-vite-readme.html` | GH-08 |
| `app/test/corpus/snapshots/11-vitejs-vite-readme.md` | GH-08 |
| `app/test/corpus/snapshots/12-withastro-astro-readme.html` | GH-08 |
| `app/test/corpus/snapshots/12-withastro-astro-readme.md` | GH-08 |
| `app/test/corpus/snapshots/13-d2l-ai-d2l-en-linear-algebra.html` | GH-08 |
| `app/test/corpus/snapshots/13-d2l-ai-d2l-en-linear-algebra.md` | GH-08 |
| `app/test/corpus/snapshots/14-tailwindlabs-tailwindcss-readme.html` | GH-08 |
| `app/test/corpus/snapshots/14-tailwindlabs-tailwindcss-readme.md` | GH-08 |
| `app/test/corpus/snapshots/15-shadcn-ui-ui-readme.html` | GH-08 |
| `app/test/corpus/snapshots/15-shadcn-ui-ui-readme.md` | GH-08 |
| `app/test/corpus/snapshots/16-fastify-fastify-readme.html` | GH-08 |
| `app/test/corpus/snapshots/16-fastify-fastify-readme.md` | GH-08 |
| `app/test/corpus/snapshots/17-expressjs-express-readme.html` | GH-08 |
| `app/test/corpus/snapshots/17-expressjs-express-readme.md` | GH-08 |
| `app/test/corpus/snapshots/18-axios-axios-readme.html` | GH-08 |
| `app/test/corpus/snapshots/18-axios-axios-readme.md` | GH-08 |
| `app/test/corpus/snapshots/19-lodash-lodash-readme.html` | GH-08 |
| `app/test/corpus/snapshots/19-lodash-lodash-readme.md` | GH-08 |
| `app/test/corpus/snapshots/20-webpack-webpack-readme.html` | GH-08 |
| `app/test/corpus/snapshots/20-webpack-webpack-readme.md` | GH-08 |
| `app/test/corpus/snapshots/21-rollup-rollup-readme.html` | GH-08 |
| `app/test/corpus/snapshots/21-rollup-rollup-readme.md` | GH-08 |
| `app/test/corpus/snapshots/22-prettier-prettier-readme.html` | GH-08 |
| `app/test/corpus/snapshots/22-prettier-prettier-readme.md` | GH-08 |
| `app/test/corpus/snapshots/23-eslint-eslint-readme.html` | GH-08 |
| `app/test/corpus/snapshots/23-eslint-eslint-readme.md` | GH-08 |
| `app/test/corpus/snapshots/24-pnpm-pnpm-readme.html` | GH-08 |
| `app/test/corpus/snapshots/24-pnpm-pnpm-readme.md` | GH-08 |
| `app/test/corpus/snapshots/25-yarnpkg-berry-readme.html` | GH-08 |
| `app/test/corpus/snapshots/25-yarnpkg-berry-readme.md` | GH-08 |
| `app/test/corpus/snapshots/26-supabase-supabase-readme.html` | GH-08 |
| `app/test/corpus/snapshots/26-supabase-supabase-readme.md` | GH-08 |
| `app/test/corpus/snapshots/27-appwrite-appwrite-readme.html` | GH-08 |
| `app/test/corpus/snapshots/27-appwrite-appwrite-readme.md` | GH-08 |
| `app/test/corpus/snapshots/28-prisma-prisma-readme.html` | GH-08 |
| `app/test/corpus/snapshots/28-prisma-prisma-readme.md` | GH-08 |
| `app/test/corpus/snapshots/29-mermaid-js-mermaid-readme.html` | GH-08 |
| `app/test/corpus/snapshots/29-mermaid-js-mermaid-readme.md` | GH-08 |
| `app/test/corpus/snapshots/30-KaTeX-KaTeX-readme.html` | GH-08 |
| `app/test/corpus/snapshots/30-KaTeX-KaTeX-readme.md` | GH-08 |
| `app/test/corpus/snapshots/31-remarkjs-remark-readme.html` | GH-08 |
| `app/test/corpus/snapshots/31-remarkjs-remark-readme.md` | GH-08 |
| `app/test/corpus/snapshots/32-mdx-js-mdx-readme.html` | GH-08 |
| `app/test/corpus/snapshots/32-mdx-js-mdx-readme.md` | GH-08 |
| `app/test/corpus/snapshots/33-syntax-tree-mdast-readme.html` | GH-08 |
| `app/test/corpus/snapshots/33-syntax-tree-mdast-readme.md` | GH-08 |
| `app/test/corpus/snapshots/34-electron-electron-readme.html` | GH-08 |
| `app/test/corpus/snapshots/34-electron-electron-readme.md` | GH-08 |
| `app/test/corpus/snapshots/35-typst-typst-readme.html` | GH-08 |
| `app/test/corpus/snapshots/35-typst-typst-readme.md` | GH-08 |
| `app/test/corpus/snapshots/36-jqlang-jq-readme.html` | GH-08 |
| `app/test/corpus/snapshots/36-jqlang-jq-readme.md` | GH-08 |
| `app/test/corpus/snapshots/37-cli-cli-readme.html` | GH-08 |
| `app/test/corpus/snapshots/37-cli-cli-readme.md` | GH-08 |
| `app/test/corpus/snapshots/38-github-docs-writing-mathematical-expressions.html` | GH-08 |
| `app/test/corpus/snapshots/38-github-docs-writing-mathematical-expressions.md` | GH-08 |
| `app/test/corpus/snapshots/39-github-docs-creating-diagrams.html` | GH-08 |
| `app/test/corpus/snapshots/39-github-docs-creating-diagrams.md` | GH-08 |
| `app/test/corpus/snapshots/40-github-docs-organizing-information-with-collapsed-sections.html` | GH-08 |
| `app/test/corpus/snapshots/40-github-docs-organizing-information-with-collapsed-sections.md` | GH-08 |
| `app/test/corpus/snapshots/41-github-docs-basic-writing-and-formatting-syntax.html` | GH-08 |
| `app/test/corpus/snapshots/41-github-docs-basic-writing-and-formatting-syntax.md` | GH-08 |
| `app/test/corpus/tsconfig.json` | GH-08 |
| `app/test/daily-driver-dom.test.ts` | FIND-13, FIND-14, FIND-15, FIND-16, FIND-17, A11Y-01, A11Y-02, A11Y-03, A11Y-04, TAB-29, TAB-30, A11Y-11, FIND-18, FIND-19, LIVE-10, LIVE-11, READ-55, READ-56, READ-57, READ-58, READ-59, READ-60, READ-61, READ-62, TAB-118, TAB-119, TAB-120, SIDE-13, SIDE-14, SIDE-15 |
| `app/test/daily-driver-logic.test.ts` | CFG-15, CFG-16, CFG-17, CFG-18, CFG-19, CFG-20, OUT-11, OUT-12, OUT-13, OUT-14, CFG-84, CFG-85, MDX-13, CFG-86, CFG-87, CFG-88, CFG-89, CFG-90 |
| `app/test/daily-driver-menu.test.ts` | FIND-13, FIND-14, FIND-15, FIND-16, FIND-17, FIND-27 |
| `app/test/daily-driver-routing.test.ts` | NAV-09, NAV-10, NAV-11, NAV-12, NAV-13, NAV-14, NAV-15, NAV-16, SEC-27, SEC-28, SEC-29, SEC-30, SEC-31, SEC-32, SEC-33, SEC-34 |
| `app/test/data-safety-dom.test.ts` | SAVE-12, SAVE-13, SAVE-14, SAVE-15, SAVE-16, SAVE-17, SAVE-42, SAVE-43, SAVE-44, SAVE-45, SAVE-66, SAVE-216, SAVE-217 |
| `app/test/default-app.test.ts` | APP-08, APP-09, APP-35, APP-36, APP-37, APP-38, APP-39 |
| `app/test/directory-sync.test.ts` | SAVE-18, SAVE-19, SAVE-20, SAVE-21, SAVE-22, SAVE-23, SAVE-24, SAVE-25, SAVE-26, SAVE-67 |
| `app/test/document-session.test.ts` | LOCK-01, LOCK-02, LOCK-03, LOCK-04, LOCK-05, LOCK-06, LOCK-07, LOCK-08, LOCK-09, LOCK-10, SAVE-68, SAVE-69, SAVE-70, SAVE-71, SAVE-72, SAVE-73, SAVE-74, SAVE-75, SAVE-76, SAVE-77, SAVE-78, SAVE-79, SAVE-80, SAVE-81, SAVE-82, SAVE-83, SAVE-84, SAVE-85, SAVE-86, SAVE-87, LOCK-11, SAVE-88, SAVE-89 |
| `app/test/document-title.test.ts` | READ-63, READ-64 |
| `app/test/dom-runner.ts` | GH-09 |
| `app/test/dormant-save.test.ts` | SAVE-90, SAVE-91 |
| `app/test/drag-export.test.ts` | OUT-15, OUT-16, OUT-17, OUT-18, OUT-19, OUT-20, OUT-21, OUT-22, OUT-23 |
| `app/test/editing-dom.test.ts` | SRC-01, SRC-02, SRC-03, SRC-04, SRC-05, SRC-06, SRC-07, SRC-08, LIVE-01, LIVE-02, LIVE-03, LIVE-04, LIVE-05, LIVE-06, LIVE-07, VIM-01, VIM-02, VIM-03, VIM-04, VIM-05, VIM-06, VIM-07, VIM-08, SRC-17, SRC-18, SRC-19, SPELL-13, SRC-20, SRC-21, SRC-22, SRC-23, SRC-24, SRC-25 |
| `app/test/editor-bindings.test.ts` | SRC-01, SRC-02, SRC-03, SRC-04, SRC-05, SRC-06, SRC-07, SRC-08, SRC-26, SRC-27, SRC-28, SRC-29, SRC-30, SRC-31, SRC-32, SRC-33, SRC-34, SRC-35, MDX-14, NAV-25 |
| `app/test/editor-closure.test.ts` | MDX-15 |
| `app/test/editor-history.test.ts` | PERF-13, PERF-14, SRC-36, SRC-37, SRC-38, MDX-16, SRC-39, SRC-40 |
| `app/test/editor-preferences.js` | CFG-21, CFG-22 |
| `app/test/editor-r2.js` | FMT-10 |
| `app/test/editor-regressions.js` | MDX-10 |
| `app/test/editor-restore-dom.test.ts` | SRC-09, SRC-10, SRC-11, SRC-12, SRC-13, SRC-14, SRC-15, SRC-16, SRC-41, MDX-17 |
| `app/test/editor-smoke.ts` | CFG-21, CFG-22, MDX-10, FMT-10 |
| `app/test/editor-text.test.ts` | SRC-42 |
| `app/test/engine-upgrades-dom.test.ts` | READ-25, READ-26, READ-27, READ-28, READ-29, READ-30, READ-31, FIND-01, FIND-02, FIND-03, FIND-04, FIND-05, FIND-06, FIND-07, FIND-08, FIND-09, FIND-10, FIND-11, FIND-12, VIM-01, VIM-02, VIM-03, VIM-04, VIM-05, VIM-06, VIM-07, LIVE-08, LIVE-09 |
| `app/test/export-job.test.ts` | OUT-01, OUT-02, OUT-03, OUT-04, OUT-05, OUT-06, OUT-07, OUT-08, OUT-09, OUT-10, OUT-11, OUT-12, OUT-13, OUT-14, OUT-24 |
| `app/test/export-write.test.ts` | CLI-44, CLI-45, CLI-46, CLI-47, CLI-48, CLI-49, CLI-50, OUT-25, OUT-26, OUT-27, OUT-28, OUT-29, OUT-30 |
| `app/test/file-actions.test.ts` | SAVE-31, SAVE-32, SAVE-33, SAVE-34, SAVE-35, SAVE-36, SAVE-37, SAVE-38, SAVE-52, SAVE-53, SAVE-92, SAVE-93, SAVE-94, SAVE-95, SAVE-96, SAVE-97, SAVE-98, SAVE-99, SAVE-100, SAVE-101, SAVE-102 |
| `app/test/file-metadata.test.ts` | SAVE-27, SAVE-28, SAVE-29, SAVE-30, SAVE-103, SAVE-104, SAVE-105, SAVE-106, SAVE-107, SAVE-108, SAVE-109, SAVE-110 |
| `app/test/file-tabs.test.ts` | TAB-65, TAB-66, TAB-67, TAB-68, TAB-69, TAB-70, TAB-71, TAB-72, TAB-73 |
| `app/test/files-tabs-dom.test.ts` | TAB-16, TAB-17, TAB-18, TAB-19, TAB-20, TAB-21, TAB-22, TAB-23, TAB-24, TAB-25, TAB-26, TAB-27, TAB-28, SAVE-31, SAVE-32, SAVE-33, SAVE-34, SAVE-35, SAVE-36, SAVE-37, SAVE-38, APP-17, APP-18, SAVE-48, TAB-74 |
| `app/test/files.test.ts` | SAVE-01, SAVE-02, SAVE-03, SAVE-04, SAVE-05, SAVE-06, SAVE-07, SAVE-08, SAVE-09, SAVE-10, SAVE-11, SAVE-111, SAVE-112, SAVE-113, SAVE-114, SAVE-115, SAVE-116, SAVE-117, SAVE-118, SAVE-119, SAVE-120, SAVE-121, SAVE-122, SAVE-123, SAVE-124, SAVE-214, SAVE-215 |
| `app/test/first-autosave.test.ts` | SAVE-12, SAVE-13, SAVE-14, SAVE-15, SAVE-16, SAVE-17, SAVE-125, SAVE-126, SAVE-127, SAVE-128 |
| `app/test/fixtures/bytes/.gitattributes` | SAVE-56 |
| `app/test/fixtures/bytes/astral.md` | SAVE-56 |
| `app/test/fixtures/bytes/binary-looking.md` | SAVE-56 |
| `app/test/fixtures/bytes/bom-crlf.md` | SAVE-56 |
| `app/test/fixtures/bytes/cr.md` | SAVE-56 |
| `app/test/fixtures/bytes/crlf.md` | SAVE-56 |
| `app/test/fixtures/bytes/invalid-utf8.md` | SAVE-120, SAVE-04 |
| `app/test/fixtures/bytes/irregular-table.md` | SAVE-56 |
| `app/test/fixtures/bytes/lf.md` | SAVE-56 |
| `app/test/fixtures/bytes/metadata.md` | SAVE-122 |
| `app/test/fixtures/bytes/mixed.md` | SAVE-56 |
| `app/test/fixtures/bytes/no-final-newline.md` | SAVE-56 |
| `app/test/fixtures/bytes/utf16be-bom.md` | SAVE-120, SAVE-05 |
| `app/test/fixtures/bytes/utf16be.md` | SAVE-120, SAVE-05 |
| `app/test/fixtures/bytes/utf16le-bom.md` | SAVE-120, SAVE-05 |
| `app/test/fixtures/bytes/utf16le.md` | SAVE-120, SAVE-05 |
| `app/test/fixtures/export-job-boundary.ts` | OUT-01, OUT-02, OUT-03, OUT-04, OUT-05, OUT-06, OUT-07, OUT-08, OUT-09, OUT-10, OUT-11, OUT-12, OUT-13, OUT-14, OUT-24 |
| `app/test/fixtures/mdx-editing.mdx` | MDX-01, MDX-02, MDX-03, MDX-04, MDX-05, MDX-06, MDX-07, MDX-08, MDX-09, MDX-34, MDX-35, MDX-36, MDX-37, MDX-38, MDX-39, MDX-40, MDX-41, MDX-42, MDX-43 |
| `app/test/fixtures/menu-boundary.ts` | FMT-14, FMT-15, FMT-16, FMT-17, FMT-18, FMT-19, FMT-20, FMT-21, FMT-22, FMT-23, FMT-24, FMT-25, FMT-26, FMT-27, FMT-28, FMT-29, FMT-30, FMT-31, FMT-32, FMT-33, FMT-34, FMT-35, FMT-36, FMT-37, FMT-38, FMT-39, FMT-40, FMT-41, FMT-42, FMT-43, FMT-44, FMT-45, FMT-46, FMT-47, FMT-121, FMT-122, FMT-123, FMT-124 |
| `app/test/fixtures/perf/.gitattributes` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/astro.mdx` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/bom.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/crlf.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/diagrams.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/fences.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/manifest.json` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/math.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/mixed.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/small.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/perf/unicode.md` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/fixtures/resource-window.ts` | SEC-21, SEC-22, SEC-41 |
| `app/test/flush-waiters.test.ts` | SAVE-129, SAVE-130 |
| `app/test/folder-files-dom.test.ts` | OPEN-01, OPEN-02, OPEN-03, OPEN-04, OPEN-05, OPEN-06, OPEN-07, OPEN-08, OPEN-09, OPEN-10, OPEN-11, OPEN-12, OPEN-13, OPEN-32 |
| `app/test/folder-files.test.ts` | OPEN-01, OPEN-02, OPEN-03, OPEN-04, OPEN-05, OPEN-06, OPEN-07, OPEN-08, OPEN-09, OPEN-10, OPEN-11, OPEN-12, OPEN-13, OPEN-33, OPEN-34, OPEN-35, OPEN-36, OPEN-37, OPEN-38, OPEN-39, OPEN-40, OPEN-41, OPEN-42, OPEN-43 |
| `app/test/folding.test.ts` | SRC-09, SRC-10, SRC-11, SRC-12, SRC-13, SRC-14, SRC-15, SRC-16, SRC-43, SRC-44, FIND-28, SRC-45, SRC-46, SRC-47 |
| `app/test/git-baseline.test.ts` | WATCH-19, WATCH-20, WATCH-21, WATCH-22, WATCH-23, WATCH-48, WATCH-49, WATCH-50, WATCH-51, WATCH-52, WATCH-53, WATCH-54, WATCH-55, WATCH-56, WATCH-57, WATCH-58, WATCH-59, WATCH-60, WATCH-61, WATCH-62 |
| `app/test/github-fidelity-dom.test.ts` | GH-09, GH-12 |
| `app/test/github-fidelity.test.ts` | GH-01, GH-02, GH-03, GH-04, GH-05, GH-06, GH-07, GH-13, GH-14, GH-15, GH-16, GH-17, GH-18, GH-19, GH-20, GH-21, GH-22, GH-23, GH-24, GH-25, GH-26, GH-27, GH-28, GH-29, GH-30, GH-31, GH-32 |
| `app/test/github-fidelity/browser.ts` | GH-09, GH-12 |
| `app/test/github-math-scaling.test.ts` | GH-33 |
| `app/test/html-sinks.test.ts` | SEC-35, SEC-36 |
| `app/test/html-to-markdown.test.ts` | CLIP-01, CLIP-02, CLIP-03, CLIP-04, CLIP-05, CLIP-06, CLIP-07, CLIP-26, CLIP-27, CLIP-28, CLIP-29, CLIP-30, CLIP-31, CLIP-32, CLIP-33, CLIP-34, CLIP-35, CLIP-36 |
| `app/test/image-store.test.ts` | CLIP-12, CLIP-13, CLIP-14, CLIP-15, CLIP-16, CLIP-17, CLIP-18, CLIP-37, CLIP-38, CLIP-39, CLIP-40, CLIP-41 |
| `app/test/incremental-blocks.test.ts` | PERF-35, PERF-36, PERF-37 |
| `app/test/inline-commands.test.ts` | FMT-01, FMT-02, FMT-03, FMT-04, FMT-05, FMT-06, FMT-14, FMT-15, FMT-16, FMT-17, FMT-18, FMT-48, FMT-49, FMT-50, FMT-51, FMT-52, FMT-53, FMT-54, FMT-55, FMT-56, FMT-57, FMT-58, FMT-59, FMT-60, FMT-61, MDX-18, MDX-19 |
| `app/test/ipc-input.test.ts` | SEC-37, SEC-38, SEC-39, SEC-40 |
| `app/test/launch-order.test.ts` | TAB-75, TAB-76, TAB-77, TAB-78, TAB-79, TAB-80, TAB-81, TAB-82, TAB-83, TAB-84, TAB-85 |
| `app/test/launch-prefetch.test.ts` | PERF-38, PERF-39, PERF-40, PERF-41, PERF-42 |
| `app/test/lifecycle-driver.test.ts` | SAVE-131, SAVE-132, SAVE-133, SAVE-134, SAVE-135 |
| `app/test/lifecycle-export.test.ts` | OUT-31, OUT-32, OUT-33, OUT-34, OUT-35, OUT-36, OUT-37 |
| `app/test/lifecycle.test.ts` | APP-10, APP-11, APP-12, APP-13, APP-14, SAVE-46, SAVE-47, SAVE-136, SAVE-137, SAVE-138, SAVE-139, SAVE-140, SAVE-141, SAVE-142, SAVE-143, SAVE-144, SAVE-145, SAVE-146, SAVE-147, SAVE-148, SAVE-149, SAVE-150, SAVE-151, SAVE-152, SAVE-153, SAVE-154, SAVE-155, SAVE-156, SAVE-157 |
| `app/test/live-block-cache.test.ts` | LIVE-12 |
| `app/test/live-context-incremental.test.ts` | LIVE-13, LIVE-14, LIVE-15, LIVE-16 |
| `app/test/live-context.test.ts` | LIVE-17, LIVE-18, LIVE-19, LIVE-20, LIVE-21, LIVE-22 |
| `app/test/live-state-oracle.test.ts` | LIVE-23 |
| `app/test/live-widget-state.test.ts` | LIVE-01, LIVE-02, LIVE-03, LIVE-04, LIVE-05, LIVE-06, LIVE-07, MDX-20, LIVE-24, LIVE-25, LIVE-26, LIVE-27, LIVE-28, LIVE-29, LIVE-30, LIVE-31, LIVE-32, LIVE-33, LIVE-34, LIVE-35, LIVE-36 |
| `app/test/local-links.test.ts` | LINK-01, LINK-02, LINK-03, LINK-04, LINK-05, LINK-06, LINK-07, LINK-08, LINK-09, LINK-10, LINK-11, LINK-12, LINK-14, LINK-15, LINK-16, MDX-21, LINK-17 |
| `app/test/login-registration.test.ts` | APP-10, APP-11, APP-12, APP-13, APP-14, APP-40, APP-41 |
| `app/test/long-names.test.ts` | SAVE-158, SAVE-159, SAVE-160, SAVE-161 |
| `app/test/markdown.test.ts` | READ-01, READ-02, READ-03, READ-04, READ-05, READ-06, READ-07, READ-08, READ-09, READ-10, GH-01, GH-02, GH-03, GH-04, GH-05, GH-06, GH-07, READ-65, READ-66, READ-67, READ-68, READ-69, READ-70, READ-71, READ-72, READ-73, READ-74, READ-75, READ-76, READ-77, READ-78, MDX-22, READ-79, READ-80, READ-81, READ-82, READ-83, READ-84, READ-85 |
| `app/test/mdx-preview.test.ts` | MDX-01, MDX-02, MDX-03, MDX-04, MDX-05, MDX-23, MDX-24, MDX-25, MDX-26, MDX-27, MDX-28, MDX-29, MDX-30, MDX-31, MDX-32, MDX-33 |
| `app/test/mdx-ranges.test.ts` | MDX-01, MDX-02, MDX-03, MDX-04, MDX-05, MDX-06, MDX-07, MDX-08, MDX-09, MDX-34, MDX-35, MDX-36, MDX-37, MDX-38, MDX-39, MDX-40, MDX-41, MDX-42, MDX-43 |
| `app/test/mdx-syntax.test.ts` | MDX-06, MDX-07, MDX-08, MDX-09, MDX-44, MDX-45, MDX-46, MDX-47, MDX-48 |
| `app/test/menu-state.test.ts` | TAB-31, TAB-32, TAB-33, TAB-40, TAB-41, TAB-42, TAB-43, TAB-44, TAB-45, TAB-46, TAB-47, TAB-48, TAB-49, TAB-50, TAB-51, TAB-52, TAB-53, TAB-54, TAB-55, TAB-56, TAB-57, TAB-58, TAB-59, TAB-60, TAB-61, TAB-62, TAB-86, TAB-87, TAB-88, TAB-89, CFG-114, CFG-115, TAB-121 |
| `app/test/metadata-warning.test.ts` | SAVE-27, SAVE-28, SAVE-29, SAVE-30, SAVE-162 |
| `app/test/metadata.test.ts` | READ-86, READ-87, READ-88, READ-89, READ-90, READ-91 |
| `app/test/missing-files.test.ts` | LOCK-12, SAVE-163, SAVE-164, SAVE-165, SAVE-166, SAVE-167, SAVE-168, SAVE-169, SAVE-170 |
| `app/test/motion-dom.test.ts` | A11Y-05, A11Y-06, A11Y-15, A11Y-16, A11Y-17, A11Y-18, A11Y-19 |
| `app/test/mount-work-document.ts` | PERF-15 |
| `app/test/mount-work-dom.test.ts` | PERF-15, PERF-43 |
| `app/test/native-context.test.ts` | SPELL-10, SPELL-11, SPELL-12, CLIP-19, CLIP-20, CLIP-21, CLIP-22, NAV-23, NAV-24, SEC-23, SEC-24, SEC-25, SEC-26, A11Y-20, A11Y-21, SPELL-14, SPELL-15, SPELL-16 |
| `app/test/native-recents.test.ts` | APP-15, APP-16, APP-42, APP-43, APP-44, APP-45 |
| `app/test/open-history.test.ts` | APP-15, APP-16, OPEN-44, OPEN-45, OPEN-46, OPEN-47 |
| `app/test/open-path.test.ts` | CLI-63, CLI-64, CLI-65, CLI-66, TAB-90 |
| `app/test/open-policy.test.ts` | LOCK-01, LOCK-02, LOCK-03, LOCK-04, LOCK-05, LOCK-06, LOCK-07, LOCK-08, LOCK-09, LOCK-10, TAB-91, TAB-92, LOCK-13 |
| `app/test/open-quickly-dom.test.ts` | OPEN-14, OPEN-15, OPEN-16, OPEN-17, OPEN-18, OPEN-19, OPEN-20, OPEN-21, OPEN-22, OPEN-23, OPEN-24, OPEN-25, OPEN-26, A11Y-01, A11Y-02, A11Y-03, A11Y-04, OPEN-48 |
| `app/test/open-quickly.test.ts` | OPEN-14, OPEN-15, OPEN-16, OPEN-17, OPEN-18, OPEN-19, OPEN-20, OPEN-21, OPEN-22, OPEN-23, OPEN-24, OPEN-25, OPEN-26, OPEN-29, OPEN-30, OPEN-31, OPEN-49, OPEN-50, OPEN-51, OPEN-52, OPEN-53, OPEN-54, OPEN-55, OPEN-56, OPEN-57, OPEN-58, OPEN-59, OPEN-60, OPEN-62, OPEN-63 |
| `app/test/open-quickly/browser.ts` | OPEN-14, OPEN-15, OPEN-16, OPEN-17, OPEN-18, OPEN-19, OPEN-20, OPEN-21, OPEN-22, OPEN-23, OPEN-24, OPEN-25, OPEN-26, A11Y-01, A11Y-02, A11Y-03, A11Y-04, OPEN-48 |
| `app/test/outline-dom.test.ts` | NAV-01, NAV-02, NAV-03, NAV-04, NAV-05, NAV-06, NAV-07, NAV-08, NAV-26 |
| `app/test/outline-rail.test.ts` | NAV-01, NAV-02, NAV-03, NAV-04, NAV-05, NAV-06, NAV-07, NAV-08, NAV-17, NAV-18, NAV-27, NAV-28, NAV-29, NAV-30 |
| `app/test/pane-styles.test.ts` | SIDE-08 |
| `app/test/paste-context.test.ts` | CLIP-42, CLIP-43, CLIP-44, CLIP-45, CLIP-46 |
| `app/test/performance.test.ts` | PERF-01, PERF-02, PERF-03, PERF-04, PERF-05, PERF-06, PERF-07, PERF-08, PERF-44, PERF-45, PERF-46, PERF-47, PERF-48, PERF-49, PERF-50, PERF-51, PERF-52, PERF-53, PERF-54, PERF-55, PERF-56 |
| `app/test/permission-recovery.test.ts` | SAVE-171 |
| `app/test/pin-restore.test.ts` | TAB-16, TAB-17, TAB-18, TAB-19, TAB-20, TAB-21, TAB-22, TAB-23, TAB-24, TAB-25, TAB-26, TAB-27, TAB-28, TAB-93, TAB-94, TAB-95, TAB-96 |
| `app/test/pinned-tabs.test.ts` | TAB-16, TAB-17, TAB-18, TAB-19, TAB-20, TAB-21, TAB-22, TAB-23, TAB-24, TAB-25, TAB-26, TAB-27, TAB-28, TAB-97, TAB-98, TAB-99, TAB-100 |
| `app/test/plain-error.test.ts` | SAVE-172, SAVE-173 |
| `app/test/preview-delay.test.ts` | SIDE-01, SIDE-02, SIDE-03, SIDE-04, SIDE-05, SIDE-09 |
| `app/test/product-feel-dom.test.ts` | FIND-20, FIND-21, FIND-22, FIND-23, FIND-24, FIND-25, FIND-26, CFG-23, CFG-24, OPEN-27, OPEN-28, APP-29, APP-30, APP-31, APP-32, APP-33, APP-34, FIND-29 |
| `app/test/prose-count.test.ts` | READ-41, READ-42, READ-43, READ-44, READ-45, READ-46, READ-49, READ-50, READ-92, READ-93, READ-94, READ-95, MDX-49, READ-96, READ-97 |
| `app/test/quicklook-security.test.ts` | QL-01, QL-02, QL-03, QL-04, QL-05, QL-06, QL-07, QL-08, QL-09, QL-10, QL-11, QL-12, QL-18, QL-19, QL-20, QL-21, QL-22, QL-23, QL-24 |
| `app/test/quit-safety.test.ts` | SAVE-174, SAVE-175, SAVE-176 |
| `app/test/r2-chrome.test.ts` | TAB-34, TAB-35, TAB-36, TAB-37, TAB-38, TAB-39, TAB-101, TAB-102 |
| `app/test/r2-reading.test.ts` | FIND-01, FIND-02, FIND-03, FIND-04, FIND-05, FIND-06, FIND-07, FIND-08, FIND-09, FIND-10, FIND-11, FIND-12, WATCH-19, WATCH-20, WATCH-21, WATCH-22, WATCH-23, FIND-30 |
| `app/test/read-interaction-dom.test.ts` | READ-11, READ-12, READ-13, READ-14, READ-15, READ-16, READ-17, READ-18, READ-19, READ-20, READ-21, READ-22, READ-23, READ-24, READ-25, READ-26, READ-27, READ-28, READ-29, READ-30, READ-31, READ-36, READ-37, READ-38, READ-39, READ-40, NAV-09, NAV-10, NAV-11, NAV-12, NAV-13, NAV-14, NAV-15, NAV-16, CLIP-08, CLIP-09, CLIP-10, CLIP-11, A11Y-07, A11Y-08, A11Y-09, A11Y-10, NAV-19, NAV-20, NAV-21, NAV-22, A11Y-12, A11Y-13, A11Y-14, FIND-31 |
| `app/test/read-once.test.ts` | SAVE-177, SAVE-178, SAVE-179, SAVE-180 |
| `app/test/reader-superpowers-dom.test.ts` | READ-11, READ-12, READ-13, READ-14, READ-15, READ-16, READ-17, READ-18, READ-19, READ-20, READ-21, READ-22, READ-23, READ-24, READ-32, READ-33, READ-34, READ-35, WATCH-09, WATCH-10, WATCH-11, WATCH-12, WATCH-13, WATCH-14, WATCH-15, WATCH-16, WATCH-17, WATCH-18, A11Y-07, A11Y-08, A11Y-09, A11Y-10, READ-47, READ-48 |
| `app/test/reading-anchor-dom.test.ts` | NAV-31 |
| `app/test/recovery-journal.test.ts` | SAVE-39, SAVE-40, SAVE-41, SAVE-49, SAVE-50, SAVE-51, SAVE-181, SAVE-182, SAVE-183, SAVE-184, SAVE-185, SAVE-186, SAVE-187 |
| `app/test/render-cache.test.ts` | PERF-09, PERF-10, PERF-57, PERF-58, PERF-59, PERF-60, PERF-61, PERF-62, PERF-63, PERF-64, PERF-65, PERF-66, PERF-67 |
| `app/test/render-core.test.ts` | PERF-68, PERF-69, PERF-70, PERF-71 |
| `app/test/render-highlighting.test.ts` | PERF-11, PERF-12, GH-34 |
| `app/test/render-scaling.test.ts` | PERF-72, PERF-73, PERF-74 |
| `app/test/render-ux.test.ts` | READ-01, READ-02, READ-03, READ-04, READ-05, READ-06, READ-07, READ-08, READ-09, READ-10, READ-51, READ-52, READ-53, READ-54, READ-98 |
| `app/test/render-work.test.ts` | PERF-75, PERF-76, PERF-77, PERF-78, PERF-79, PERF-80, PERF-81, PERF-82, PERF-83 |
| `app/test/render-worker.test.ts` | PERF-84, PERF-85, PERF-86, PERF-87, PERF-88, PERF-89, PERF-90, PERF-91, PERF-92, PERF-93, PERF-94, PERF-95, PERF-96, PERF-97, PERF-98, PERF-99, PERF-100, PERF-101, PERF-102, PERF-103, PERF-104, PERF-105, PERF-106 |
| `app/test/renderer-behavior.test.ts` | READ-99 |
| `app/test/renderer/app-chrome.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-63, TAB-64 |
| `app/test/renderer/background-change.ts` | WATCH-01, WATCH-02, WATCH-03, WATCH-04, WATCH-05, WATCH-06, WATCH-07, WATCH-08, WATCH-24 |
| `app/test/renderer/behavior.ts` | READ-99 |
| `app/test/renderer/daily-driver.ts` | FIND-13, FIND-14, FIND-15, FIND-16, FIND-17, A11Y-01, A11Y-02, A11Y-03, A11Y-04, TAB-29, TAB-30, A11Y-11, FIND-18, FIND-19, LIVE-10, LIVE-11, READ-55, READ-56, READ-57, READ-58, READ-59, READ-60, READ-61, READ-62 |
| `app/test/renderer/data-safety.ts` | SAVE-12, SAVE-13, SAVE-14, SAVE-15, SAVE-16, SAVE-17, SAVE-42, SAVE-43, SAVE-44, SAVE-45, SAVE-66 |
| `app/test/renderer/editing.ts` | SRC-01, SRC-02, SRC-03, SRC-04, SRC-05, SRC-06, SRC-07, SRC-08, LIVE-01, LIVE-02, LIVE-03, LIVE-04, LIVE-05, LIVE-06, LIVE-07, VIM-01, VIM-02, VIM-03, VIM-04, VIM-05, VIM-06, VIM-07, VIM-08, SRC-17, SRC-18, SRC-19, SPELL-13, SRC-20, SRC-21, SRC-22, SRC-23, SRC-24, SRC-25 |
| `app/test/renderer/editor-restore.ts` | SRC-09, SRC-10, SRC-11, SRC-12, SRC-13, SRC-14, SRC-15, SRC-16, SRC-41, MDX-17 |
| `app/test/renderer/engine-upgrades.ts` | READ-25, READ-26, READ-27, READ-28, READ-29, READ-30, READ-31, FIND-01, FIND-02, FIND-03, FIND-04, FIND-05, FIND-06, FIND-07, FIND-08, FIND-09, FIND-10, FIND-11, FIND-12, VIM-01, VIM-02, VIM-03, VIM-04, VIM-05, VIM-06, VIM-07, LIVE-08, LIVE-09 |
| `app/test/renderer/files-tabs.ts` | TAB-16, TAB-17, TAB-18, TAB-19, TAB-20, TAB-21, TAB-22, TAB-23, TAB-24, TAB-25, TAB-26, TAB-27, TAB-28, SAVE-31, SAVE-32, SAVE-33, SAVE-34, SAVE-35, SAVE-36, SAVE-37, SAVE-38, APP-17, APP-18, SAVE-48, TAB-74 |
| `app/test/renderer/folder-files.ts` | OPEN-01, OPEN-02, OPEN-03, OPEN-04, OPEN-05, OPEN-06, OPEN-07, OPEN-08, OPEN-09, OPEN-10, OPEN-11, OPEN-12, OPEN-13, OPEN-32 |
| `app/test/renderer/live-oracle.ts` | LIVE-23 |
| `app/test/renderer/motion.ts` | A11Y-05, A11Y-06, A11Y-15, A11Y-16, A11Y-17, A11Y-18, A11Y-19 |
| `app/test/renderer/mount-work.ts` | PERF-15, PERF-43 |
| `app/test/renderer/outline.ts` | NAV-01, NAV-02, NAV-03, NAV-04, NAV-05, NAV-06, NAV-07, NAV-08, NAV-26 |
| `app/test/renderer/product-feel.ts` | FIND-20, FIND-21, FIND-22, FIND-23, FIND-24, FIND-25, FIND-26, CFG-23, CFG-24, OPEN-27, OPEN-28, APP-29, APP-30, APP-31, APP-32, APP-33, APP-34, FIND-29 |
| `app/test/renderer/r2-chrome.ts` | TAB-34, TAB-35, TAB-36, TAB-37, TAB-38, TAB-39, TAB-101, TAB-102 |
| `app/test/renderer/r2-reading.ts` | FIND-01, FIND-02, FIND-03, FIND-04, FIND-05, FIND-06, FIND-07, FIND-08, FIND-09, FIND-10, FIND-11, FIND-12, WATCH-19, WATCH-20, WATCH-21, WATCH-22, WATCH-23, FIND-30 |
| `app/test/renderer/read-interaction.ts` | READ-11, READ-12, READ-13, READ-14, READ-15, READ-16, READ-17, READ-18, READ-19, READ-20, READ-21, READ-22, READ-23, READ-24, READ-25, READ-26, READ-27, READ-28, READ-29, READ-30, READ-31, READ-36, READ-37, READ-38, READ-39, READ-40, NAV-09, NAV-10, NAV-11, NAV-12, NAV-13, NAV-14, NAV-15, NAV-16, CLIP-08, CLIP-09, CLIP-10, CLIP-11, A11Y-07, A11Y-08, A11Y-09, A11Y-10, NAV-19, NAV-20, NAV-21, NAV-22, A11Y-12, A11Y-13, A11Y-14, FIND-31 |
| `app/test/renderer/reader-superpowers.ts` | READ-11, READ-12, READ-13, READ-14, READ-15, READ-16, READ-17, READ-18, READ-19, READ-20, READ-21, READ-22, READ-23, READ-24, READ-32, READ-33, READ-34, READ-35, WATCH-09, WATCH-10, WATCH-11, WATCH-12, WATCH-13, WATCH-14, WATCH-15, WATCH-16, WATCH-17, WATCH-18, A11Y-07, A11Y-08, A11Y-09, A11Y-10, READ-47, READ-48 |
| `app/test/renderer/reading-anchor.ts` | NAV-31 |
| `app/test/renderer/render-ux.ts` | READ-01, READ-02, READ-03, READ-04, READ-05, READ-06, READ-07, READ-08, READ-09, READ-10, READ-51, READ-52, READ-53, READ-54, READ-98 |
| `app/test/renderer/scroll-sync-fixture.ts` | SIDE-01, SIDE-02, SIDE-03, SIDE-04, SIDE-05, SIDE-06, SIDE-07, SIDE-12 |
| `app/test/renderer/startup.ts` | TAB-103 |
| `app/test/renderer/tab-design.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-37, TAB-38, TAB-39, TAB-104 |
| `app/test/renderer/tab-sidebar.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-117 |
| `app/test/renderer/ux-app.ts` | FIND-20, FIND-21, FIND-22, FIND-23, FIND-24, FIND-25, FIND-26, FIND-32 |
| `app/test/renderer/work.ts` | PERF-75, PERF-76, PERF-77, PERF-78, PERF-79, PERF-80, PERF-81, PERF-82, PERF-83 |
| `app/test/renderer/writing.ts` | CLIP-01, CLIP-02, CLIP-03, CLIP-04, CLIP-05, CLIP-06, CLIP-07, CLIP-08, CLIP-09, CLIP-10, CLIP-11, CLIP-12, CLIP-13, CLIP-14, CLIP-15, CLIP-16, CLIP-17, CLIP-18, CLIP-23, CLIP-24, CLIP-25 |
| `app/test/resource-policy-dom.test.ts` | SEC-21, SEC-22, SEC-41 |
| `app/test/resource-policy.test.ts` | SEC-11, SEC-12, SEC-13, SEC-14, SEC-15, SEC-16, SEC-17, SEC-18, SEC-19, SEC-20, SEC-42, SEC-43, SEC-44 |
| `app/test/sanitize-static.test.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-45, SEC-46, SEC-47 |
| `app/test/sanitizer.test.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/browser.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/duplicate-browser.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/fixtures.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/hostile.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-48, SEC-49, SEC-50, SEC-51 |
| `app/test/sanitizer/static-browser.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-45, SEC-46, SEC-47 |
| `app/test/sanitizer/static-document-browser.ts` | SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06, SEC-07, SEC-08, SEC-09, SEC-10, SEC-45, SEC-46, SEC-47 |
| `app/test/sanitizer/theme-browser.ts` | CFG-15, CFG-16, CFG-17, CFG-18, CFG-19, CFG-20, CFG-108, CFG-109, CFG-110, NAV-47, CFG-111, CFG-112 |
| `app/test/save-exchange.test.ts` | SAVE-18, SAVE-19, SAVE-20, SAVE-21, SAVE-22, SAVE-23, SAVE-24, SAVE-25, SAVE-26, SAVE-188, SAVE-189, SAVE-190, SAVE-191, SAVE-192, SAVE-193, SAVE-194, SAVE-195, SAVE-196, SAVE-197, SAVE-198, SAVE-199, SAVE-200, SAVE-201, SAVE-202, SAVE-203, SAVE-204 |
| `app/test/scroll-geometry.test.ts` | SIDE-10, SIDE-11 |
| `app/test/scroll-sync.test.ts` | SIDE-01, SIDE-02, SIDE-03, SIDE-04, SIDE-05, SIDE-06, SIDE-07, SIDE-12 |
| `app/test/search-ranking.test.ts` | NAV-32, NAV-33, NAV-34, NAV-35, NAV-36, NAV-37, NAV-38 |
| `app/test/section-slice.test.ts` | NAV-39, NAV-40, NAV-41, NAV-42, NAV-43, NAV-44, NAV-45, NAV-46 |
| `app/test/security-regressions.test.ts` | SEC-21, SEC-22, SEC-52, SEC-53, SEC-54, SEC-55, SEC-56, SEC-57, SEC-58, SEC-59, SEC-60, SEC-61 |
| `app/test/settings-apply.test.ts` | CFG-91, CFG-92 |
| `app/test/settings.test.ts` | CFG-15, CFG-16, CFG-17, CFG-18, CFG-19, CFG-20, APP-19, APP-20, CFG-25, CFG-26, CFG-27, CFG-28, CFG-29, CFG-30, CFG-31, CFG-32, CFG-33, CFG-34, CFG-35, CFG-36, CFG-37, CFG-38, CFG-39, CFG-40, CFG-41, CFG-42, CFG-43, CFG-44, CFG-45, CFG-46, CFG-47, CFG-48, CFG-49, CFG-50, CFG-51, CFG-52, CFG-53, CFG-54, CFG-55, CFG-56, CFG-57, CFG-58, CFG-59, CFG-60, CFG-61, CFG-93, CFG-94, CFG-95, CFG-96, CFG-97, CFG-98, CFG-99, CFG-100, CFG-101, CFG-102, CFG-103, CFG-104, CFG-105, CFG-106, CFG-107 |
| `app/test/source-transaction-cost.test.ts` | PERF-107 |
| `app/test/spelling-scope.test.ts` | SPELL-01, SPELL-02, SPELL-03, SPELL-04, SPELL-05, SPELL-06, SPELL-07, SPELL-08, SPELL-09, SPELL-17, SPELL-18, MDX-50 |
| `app/test/startup-dom.test.ts` | TAB-103 |
| `app/test/static-html.test.ts` | OUT-01, OUT-02, OUT-03, OUT-04, OUT-05, OUT-06, OUT-07, OUT-08, OUT-09, OUT-10, OUT-38, OUT-39, SPELL-19, OUT-40, MDX-51, OUT-41, OUT-42 |
| `app/test/stream-owners.test.ts` | CLI-120, CLI-121, CLI-122, CLI-123, CLI-124, CLI-125, CLI-126, CLI-127 |
| `app/test/tab-design.test.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-37, TAB-38, TAB-39, TAB-104 |
| `app/test/tab-labels.test.ts` | TAB-105, TAB-106, TAB-107, TAB-108 |
| `app/test/tab-layout.test.ts` | TAB-109, TAB-110, TAB-111, TAB-112, OPEN-61, TAB-113 |
| `app/test/tab-presentation.test.ts` | TAB-114, TAB-115, TAB-116 |
| `app/test/tab-sidebar.test.ts` | TAB-01, TAB-02, TAB-03, TAB-04, TAB-05, TAB-06, TAB-07, TAB-08, TAB-09, TAB-10, TAB-11, TAB-12, TAB-13, TAB-14, TAB-15, TAB-117 |
| `app/test/table-commands.test.ts` | FMT-07, FMT-08, FMT-09, FMT-34, FMT-35, FMT-36, FMT-37, FMT-38, FMT-39, FMT-40, FMT-41, FMT-42, FMT-43, FMT-44, FMT-45, FMT-46, FMT-47, FMT-62, FMT-63, FMT-64, FMT-65, FMT-66, FMT-67, FMT-68, FMT-69, FMT-70, FMT-71, FMT-72, FMT-73, FMT-74, FMT-75, FMT-76, FMT-77 |
| `app/test/tables.test.ts` | FMT-07, FMT-08, FMT-09, FMT-11, FMT-12, FMT-13, FMT-78, FMT-79 |
| `app/test/task-list.test.ts` | FMT-80, FMT-81 |
| `app/test/tasks.test.ts` | NAV-19, NAV-20, NAV-21, NAV-22, FMT-82, FMT-83, FMT-84, FMT-85, FMT-86, FMT-87, FMT-88, MDX-52, FMT-89 |
| `app/test/themes.test.ts` | CFG-15, CFG-16, CFG-17, CFG-18, CFG-19, CFG-20, CFG-108, CFG-109, CFG-110, NAV-47, CFG-111, CFG-112 |
| `app/test/three-way-merge.test.ts` | SAVE-42, SAVE-43, SAVE-44, SAVE-45, SAVE-205, SAVE-206, SAVE-207, SAVE-208, SAVE-209, SAVE-210, SAVE-211, SAVE-212, SAVE-213 |
| `app/test/typing-cpu.test.ts` | PERF-108, PERF-109 |
| `app/test/typing-work.test.ts` | PERF-110, PERF-111, PERF-112, PERF-113 |
| `app/test/update-install.test.ts` | APP-46, APP-47, APP-48, APP-49, APP-50, APP-51 |
| `app/test/update-policy.test.ts` | APP-01, APP-02, APP-03, APP-04, APP-05, APP-06, APP-07, APP-52, APP-53, APP-54, APP-55, APP-57 |
| `app/test/updater-behavior.test.ts` | APP-01, APP-02, APP-03, APP-04, APP-05, APP-06, APP-07, APP-56 |
| `app/test/updater/headless.ts` | APP-01, APP-02, APP-03, APP-04, APP-05, APP-06, APP-07, APP-56 |
| `app/test/updater/mac-headless.ts` | APP-01, APP-02, APP-03, APP-04, APP-05, APP-06, APP-07, APP-56 |
| `app/test/url-resolver.test.ts` | SEC-11, SEC-12, SEC-13, SEC-14, SEC-15, SEC-16, SEC-17, SEC-18, SEC-19, SEC-20, SEC-62, SEC-63, SEC-64, SEC-65, SEC-66, SEC-67, SEC-68, SEC-69 |
| `app/test/ux-app.test.ts` | FIND-20, FIND-21, FIND-22, FIND-23, FIND-24, FIND-25, FIND-26, FIND-32 |
| `app/test/watch-names.test.ts` | WATCH-63, SPELL-20 |
| `app/test/watch-order.test.ts` | WATCH-64, WATCH-65, WATCH-66, WATCH-67, WATCH-68, WATCH-69, WATCH-70, WATCH-71, WATCH-72, WATCH-73, WATCH-74, WATCH-75, WATCH-76, WATCH-77, WATCH-78, WATCH-79 |
| `app/test/watch-session.test.ts` | WATCH-01, WATCH-02, WATCH-03, WATCH-04, WATCH-05, WATCH-06, WATCH-07, WATCH-08, LOCK-01, LOCK-02, LOCK-03, LOCK-04, LOCK-05, LOCK-06, LOCK-07, LOCK-08, LOCK-09, LOCK-10, WATCH-80, WATCH-81, WATCH-82, WATCH-83, WATCH-84, WATCH-85, LOCK-14, WATCH-86, WATCH-87, WATCH-88, WATCH-89 |
| `app/test/window-theme.test.ts` | CFG-113 |
| `app/test/windows-cli.test.ts` | CLI-72, CLI-73, CLI-128 |
| `app/test/windows-preview.test.ts` | QL-17, QL-25 |
| `app/test/writing-commands.test.ts` | FMT-01, FMT-02, FMT-03, FMT-04, FMT-05, FMT-06, FMT-19, FMT-20, FMT-21, FMT-22, FMT-23, FMT-24, FMT-25, FMT-26, FMT-27, FMT-28, FMT-29, FMT-30, FMT-31, FMT-32, FMT-33, FMT-90, FMT-91, FMT-92, FMT-93, FMT-94, FMT-95, FMT-96, FMT-97, FMT-98, FMT-99, FMT-100, FMT-101, FMT-102, MDX-53, FMT-103, FMT-104, FMT-105, FMT-106, FMT-107, FMT-108, FMT-109 |
| `app/test/writing-discovery.test.ts` | LOCK-01, LOCK-02, LOCK-03, LOCK-04, LOCK-05, LOCK-06, LOCK-07, LOCK-08, LOCK-09, LOCK-10, TAB-31, TAB-32, TAB-33, FMT-110, FMT-111, FMT-112, LOCK-15 |
| `app/test/writing-dom.test.ts` | CLIP-01, CLIP-02, CLIP-03, CLIP-04, CLIP-05, CLIP-06, CLIP-07, CLIP-08, CLIP-09, CLIP-10, CLIP-11, CLIP-12, CLIP-13, CLIP-14, CLIP-15, CLIP-16, CLIP-17, CLIP-18, CLIP-23, CLIP-24, CLIP-25 |
| `app/test/writing-edges.test.ts` | FMT-113, FMT-114, FMT-115, FMT-116, FMT-117, FMT-118, FMT-119, FMT-120 |
| `app/test/writing-menu.test.ts` | FMT-14, FMT-15, FMT-16, FMT-17, FMT-18, FMT-19, FMT-20, FMT-21, FMT-22, FMT-23, FMT-24, FMT-25, FMT-26, FMT-27, FMT-28, FMT-29, FMT-30, FMT-31, FMT-32, FMT-33, FMT-34, FMT-35, FMT-36, FMT-37, FMT-38, FMT-39, FMT-40, FMT-41, FMT-42, FMT-43, FMT-44, FMT-45, FMT-46, FMT-47, FMT-121, FMT-122, FMT-123, FMT-124 |

Count each literal fixture once, before expanding loops over line endings or platforms. An adapter must decode the TypeScript literals. The GitHub pairs compare normalized structure, not identical HTML. Exclude generated or randomized inputs, executable scenarios and cases that compute their expected result using the old implementation.

## Reusable data cases

| Path | Cases | Form |
| --- | --- | --- |
| `app/test/sanitizer/fixtures.ts` | 28 | Author HTML or Markdown and policy flags to sanitized HTML |
| `app/test/byte-text.test.ts` | 4 | Mixed endings to preferred inserted ending |
| `app/test/document-title.test.ts` | 8 | Source and optional path to title |
| `app/test/editor-bindings.test.ts` | 15 | Nine Enter pairs and six list indentation triples with offsets |
| `app/test/html-to-markdown.test.ts` | 27 | 17 HTML to Markdown cases, two cell round trips and eight visible HTML round trips |
| `app/test/inline-commands.test.ts` | 33 | Source, format and selection offsets or substring to edited source |
| `app/test/live-widget-state.test.ts` | 6 | Fenced text to rendered code |
| `app/test/metadata.test.ts` | 6 | YAML header to closed flag |
| `app/test/paste-context.test.ts` | 8 | Selected word in source to link eligibility |
| `app/test/prose-count.test.ts` | 22 | Source and optional MDX flag to word and character counts |
| `app/test/spelling-scope.test.ts` | 11 | Source to ordered exemptions |
| `app/test/url-resolver.test.ts` | 7 | Forbidden URL strings to null in both URL contexts |
| `app/test/corpus/manifest.json` | 41 | Pinned Markdown and GitHub article HTML pairs listed in the manifest |
| Total | 216 | Static examples |

## Differences worth keeping

The old default in `docs/config.md` permits remote images. Opening a document can then disclose the reader's address to an image host. Blood makes no such request.

The old root search in `app/src/main/document-urls.ts` lists ancestor directories up to the filesystem root. Blood checks fixed marker names, stops at the home and volume boundaries, and leaves an unmarked document in its own folder. A site configuration supplies a name only. The link checker never evaluates it.

## Local checks on December 26

The application code ended at 0cc332d. One release build passed all 26 default names in `tools/proofs` plus preferences.py. The project-links and config-files.py proofs also passed with that executable. The native session wrapper ran 24 tests with zero refusals. The app wrapper refused 15 session tests because it lacked the native service wiring. Use `pkg/session/alone test --engine native --release --timeout 120 -k session.` for this package. The final `./app/alone test -k config` and `./app/alone test -k links` selected 7 and 13 tests with zero refusals.

The default `--headless-render` of `blood/app/proof/live.md` at 760 by 760 in light mode matched the pre-layout-change PNG byte for byte. The preferences.py proof checks the actual font, line and column metrics in two open readers and after restart. VoiceOver still needs a person.

### What failed with a disabled command

In the Mac queue, `python3 -B app/proof/disabled.py` builds a private copy. Have the ordinary release executable at `build/simplemd-blood` and compile read_pdf first. For this run, T3 Code stayed in front during the first window attempt. The retry reused the private executable. Starting load was 6.90, 9.16, 10.86. Each trial suppressed one command in Desk.command. These 40 trials failed their proofs. They test the command path only.

| Proof | Disabled commands that caused a failure |
| --- | --- |
| editor | Edit, Undo, Redo, Bold, Italic, Insert Image |
| actions | Move, Save As, Duplicate, Replace, Line Numbers, Wrap |
| navigation | Back, Forward, Copy as Markdown |
| picker | Open Quickly, command palette, folder files, copy section, reopen |
| review | Lock, Pin, Next Change |
| tables | Copy TSV, Sort |
| viewer | View Picture |
| patterns | Regular Expressions, Find Next |
| links | Check Local Links |
| output | PDF, HTML |
| split | Split, Focus Other Pane |
| typography | GitHub style, zoom in, actual size, increase reading size |
| outline-zen | Zen, Outline |
| settings.py | Settings |

One more trial stayed green. The navigation proof presses Control+G. `blood/app/typing.blood` puts Go to Line directly on the editor queue, bypassing Desk.command. That proof cannot establish menu dispatch.

### Recovery

The discard.py proof killed the guarded process before unlink, after unlink and after directory sync. It recovered both complete drafts before removal and only the other draft afterward. Neither source file changed. The three-document quit proof saved one file, discarded another and kept the third open on Cancel.

One instrumented run of `blood/app/proof/editor_measure.py` used mixed with 50,000 steps per seed. Seeds 266092 and 266098 used autosave on. Seeds 266093 and 266107 used it off. All 200,000 steps passed at starting load 36.20, 28.02, 23.87. For both stress drivers, disposable copies wrote the autosave flag into each private config before launch, on for even seeds or interruption indexes and off for odd ones.

With kills 1000 926612 at starting load 19.55, 25.13, 23.32, two processes exceeded the three-second journal deadline at line 215 of `blood/app/proof/mixed.in`. The supervisor reported index 927509 after five acknowledgements. A replay with the same seeds and deadline added full sync timing and timeout state to the disposable build. It checked the last acknowledged or in-flight version in each tab across 1,000 kills with 17,524 acknowledgements at starting load 9.20, 11.34, 14.94. The initial delay remains unexplained. Reproduce it before drawing conclusions about disk or scheduler latency.

## Reproduction notes for other owners

- In the tab strip, open two Markdown files, then set tab-style to sidebar. The native strip stays across the top. CFG-50 remains open.
- In a folder of 301 numbered notes, open the last one and choose Files in This Folder. The native picker sends the first 300 names regardless of the active file. OPEN-03 calls for a neighborhood around that file.
- In Read, open a document with an HTML id of `one` followed by a Markdown heading named One. Compare the destinations for #one and #one-1 with Check Local Links. The checker stores anchors in a set and cannot distinguish this collision. LINK-17 remains open.
