# Reader coverage

This covers the Reader list in FEATURES.md. Works means the listed action exists. Partly means the action differs or the check covers only part of it. Missing means the reader has no such action. A source check only establishes what the code implements.

| ID | Status | Check |
|---|---|---|
| TAB-47 | partly | Window Cmd-O reached the panel handler with a supplied result. The actual panel needs a person. |
| OPEN-72 | partly | The panel accepts several files in app.m. The delegate opened successive good and bad files in the window test. |
| OPEN-64 | partly | The real view accepted a file URL on the private drop board. Unsupported extensions need work. |
| APP-31 | partly | Window Open Recent restored a place. The empty page lists more than five files. |
| READ-01 | works | The window opened first.md in Read. |
| READ-63 | partly | Desk uses the filename, ignoring metadata and H1. |
| READ-51 | works | The metadata comparison starts collapsed. |
| GH-01 | works | Both alert pictures show five types. |
| GH-03 | works | The lists picture and accessibility rows show checked and unchecked tasks. |
| GH-04 | works | The details picture shows bold text inside an open disclosure and hides a closed one. |
| MDX-01 | partly | The generated JSX case made no request. There is no separate MDX preview. |
| READ-02 | partly | The code pictures show native highlighting. Token colors differ from Shiki. |
| READ-102 | partly | The code picture shows Wrap. Pane.do_deed toggles a block. No accessibility pressed state. |
| READ-03 | partly | The code picture shows Copy and Pane.do_deed calls code_at. No button click proof. |
| READ-04 | works | The math picture shows inline fractions, roots and scripts. |
| READ-05 | works | The math picture shows display integrals, cases, matrices and sums. |
| READ-06 | partly | Two diagram kinds and a fallback in charts.md. The package supports twelve families. |
| READ-25 | missing | Pane.key has no image viewer. |
| READ-11 | partly | Pane.wheel routes horizontal deltas to area_at and slide. No trackpad check. |
| READ-13 | missing | The table layout has no sort action. |
| READ-22 | missing | Selection copies tabs. No table export command. |
| FIND-01 | works | The drive finds 59 matches for needle. |
| FIND-02 | works | The case test in select_tests and the Exact button in Pane.pressed cover both modes. |
| FIND-03 | missing | Search accepts literals. |
| FIND-10 | partly | The drive repeats an open search. Closing clears the matches needed by Pane.step. |
| NAV-01 | partly | The window shortcut opens Outline. No footer button. |
| NAV-06 | partly | The window test filters and clicks Section 42. Enter selects the first result. Space types in the filter. |
| NAV-19 | missing | No task navigator in menus. |
| READ-41 | missing | No word count in Pane.draw. |
| NAV-09 | works | The drive opens second.md at its middle anchor. |
| NAV-15 | works | The drive returns to first.md. |
| NAV-16 | partly | Pane.travel handles Forward. The drive only tested Back. |
| NAV-52 | missing | No section copy in Outline. |
| TAB-48 | works | Window Cmd-T added a native tab. |
| TAB-41 | partly | Window performClose worked. The shell owns Cmd-W. |
| TAB-22 | missing | Desk has no closed tab history. |
| TAB-46 | missing | No pin command in menus. |
| TAB-25 | missing | A pane owns one window with no split. |
| TAB-31 | missing | No command palette in menus. |
| OPEN-14 | missing | No Open Quickly command. |
| OPEN-01 | missing | The empty window lists recent files only. |
| TAB-42 | missing | No Zen command in menus. |
| CFG-122 | partly | The window followed both app appearance changes. System switching needs a person. |
| CFG-118 | missing | View zoom changes the full page. No separate reading size control. |
| CFG-16 | missing | Theme.make uses Editorial only. |
| READ-57 | partly | The View menu binds Command+= to zoom_step. No physical keyboard check. |
| WATCH-01 | missing | The watcher reloads without change marks. |
| WATCH-03 | missing | No Mark Seen command. |
| WATCH-06 | missing | The replacement test preserves a line. There is no tail mode. |
| LOCK-01 | missing | No review lock in Desk. |
| OUT-11 | missing | No print command in menus. |
| OUT-12 | missing | No PDF export in menus. |
| OUT-01 | missing | No HTML export in menus. |
| QL-04 | missing | No Quick Look extension in the app build. |
