# Reader coverage

This covers the Reader list in FEATURES.md. Works means the listed action exists. Partly means the action differs or the check covers only part of it. Missing means the reader has no such action. A source check only establishes what the code implements.

| ID | Status | Check |
|---|---|---|
| TAB-47 | partly | Window Cmd-O reached the panel handler with a supplied result. The actual panel needs a person. |
| OPEN-72 | partly | The panel accepts several files in app.m. The delegate opened successive good and bad files in the window test. |
| OPEN-64 | partly | drop checks a private pasteboard with an image, a directory named chapter.md, a zip file, text, an extensionless file and mkd. The directory opens a file list. The zip produces a reason. A real multi-file drop over an editor remains untested. |
| APP-31 | works | The welcome page filters Markdown extensions, shows the parent name beside each file and stops after five. drop checks the five button paths against a mixed history. |
| READ-01 | works | The window opened first.md in Read. |
| READ-63 | partly | The page title test covers quoted, numeric and folded titles, H1 with inline formatting, a filename stem and Untitled. The metadata reader supports a subset of YAML and reads at most 64 KiB. |
| READ-51 | works | The metadata comparison starts collapsed. |
| GH-01 | works | Both alert pictures show five types. |
| GH-03 | works | The lists picture and accessibility rows show checked and unchecked tasks. |
| GH-04 | works | The details picture shows bold text inside an open disclosure and hides a closed one. |
| MDX-01 | works | The generated JSX case made no request. The MDX reader draws static component labels and children. See app/proof/components.mdx and pictures/mdx. app/proof/mdx_output.py also checks that no script or image node is exported. |
| READ-02 | partly | The code pictures show native highlighting. Token colors differ from Shiki. |
| READ-102 | works | controls clicks one of two Wrap buttons, checks their opposite accessibility values and unchanged Source setting, and turns wrapping off in the palette. |
| READ-03 | works | controls clicks Copy and compares the private clipboard including the final newline and no fences. |
| READ-04 | works | The math picture shows inline fractions, roots and scripts. |
| READ-05 | works | The math picture shows display integrals, cases, matrices and sums. |
| READ-06 | partly | Two diagram kinds and a fallback in charts.md. The package supports parts of seventeen families. See pkg/diagram/RESULT.md for activation, routing and multiplicity checks. |
| READ-25 | partly | app/proof/viewer opens with Return in Read, cycles visible pictures and opens View Picture with Return in the Side by Side palette. It checks the original bytes. Split editing keeps plain Return for newlines. Individual pictures lack keyboard focus. See pictures/viewer. |
| READ-11 | partly | Pane.wheel routes horizontal deltas to area_at and slide. No trackpad check. |
| READ-13 | partly | long-table clicks a header and uses the keyboard picker on 150 rows. The 250-row page test checks both directions, source order, index restoration and unchanged bytes. Multi-block sorting is bounded. table_tests.blood compares durations, byte sizes and numbered labels. Locale sorting remains open. |
| READ-22 | partly | tables and long-table compare the private clipboard after sorting. The page test checks 250 rows across slices. Raw HTML tables still lack this action. |
| FIND-01 | works | The drive finds 59 matches for needle. |
| FIND-02 | works | The case test in select_tests and the Exact button in Pane.pressed cover both modes. |
| FIND-03 | works | patterns toggles regular expressions through the palette, tests a query after Unicode text and rejects an invalid pattern. The reader searches shown text one block at a time, skips empty matches and limits long searches. |
| FIND-10 | works | patterns closes Find, sends Command+G and checks the next result, then repeats backward. |
| NAV-01 | works | controls clicks the footer icon and verifies the outline row. The window proof covers the shortcut. |
| NAV-06 | partly | The window test filters and clicks Section 42. routes.py uses the arrow keys, Home, End and Enter to navigate results. Space types in the filter. |
| NAV-19 | partly | The footer opens Tasks. The picker proof checks two task labels and selects the second by keyboard. The list follows source order, including footnotes. |
| READ-41 | partly | The reader counts prose between frames. The page test covers links, Unicode, metadata, code and task markers. The prose tests also check HTML blocks, scripts and JSX children. Raw HTML over 512 KiB and incomplete JSX can differ. See pictures/reader/changes-light.png. |
| NAV-09 | works | The drive opens second.md at its middle anchor. |
| NAV-15 | works | The drive returns to first.md. |
| NAV-16 | works | navigation follows a local link, goes Back and then Forward, and locates the target word again. |
| NAV-52 | partly | Copy Section takes the section at the reading position. The page test checks CRLF and subheadings. The picker proof checks the copied text. Native clipboard failure has a separate message. outline-zen right-clicks a filtered row and verifies the child section on a private pasteboard. Real clipboard failures remain untested. |
| TAB-48 | works | Window Cmd-T added a native tab. |
| TAB-41 | works | zen sends Command+W through the Window menu. The active second tab closes and the first remains. The action calls performClose so pin and save checks still run. |
| TAB-22 | works | The picker proof closes a saved file and reopens it in the session. Cmd-Shift-T uses up to 40 recent direct opens. A missing file shows the open error. |
| TAB-46 | partly | Pin Tab protects a tab against ordinary close. Pinned tabs come first in Open Quickly. The picker proof unpins and closes. review restores the pin when the user reopens that path after restart. routes.py invokes the native Pin Tab menu item and checks protection after restoring the tab list. Native tab order still differs. |
| TAB-25 | partly | split checks scrolling, focus and resize. right checks selection, Copy, Find Next, an anchor, a recorded web link and a local link that opens read only in a separate tab. The right reader borrows the previous document. Editing or Outline ends the split. The by-hand session remains open. |
| TAB-31 | partly | Cmd-Shift-P filters the menu list with shortcut hints. The picker proof runs Outline by typing otln. Native window commands and some editor availability rules remain open. |
| OPEN-14 | works | picker checks immediate tab results and keyboard switching. nearby finds an unopened file below the current folder after typing. Git and machine scopes remain open. |
| OPEN-01 | partly | Files in This Folder lists visible Markdown siblings on request. The picker proof checks Finder order, mixed extensions, a hidden file and a subfolder. folders.py checks the last file of 10,000. The list centers up to 300 names on the current file and clears above 20,000 entries. |
| TAB-42 | works | zen sends Command+Shift+J, checks that the native title strip is hidden and the top inset is zero after resize, then restores both tabs. Escape also restores the strip. outline-zen moves to the top edge and away, then checks the title strip both times. |
| CFG-122 | partly | The window followed both app appearance changes. settings.py checks separate palettes across two editors. System switching needs a person. |
| CFG-118 | works | typography clicks the reader toolbar, exercises 10 and 40 px, switches to fixed 16 px, restores 21 px and checks restart. |
| CFG-16 | works | The page test checks the 16 px body, 24 px line, 980 px limit and reflow. GitHub style uses the system face. See pictures/themes for all four color pairs. |
| READ-57 | works | The inactive window received Command+= and verified zoom 1.1 with reading size still 21 px. |
| WATCH-01 | partly | ChangesOnDisk compares against the first version until Mark Seen. A page test covers two rewrites and reversion. Separate marks, deletion ticks and keyboard navigation use a bounded line comparison. change_tests checks separate marks after 120 inserted or deleted lines. Repeated text and the comparison limit can still group distant changes. See pictures/review. |
| WATCH-03 | works | Mark Seen clears the baseline and visible span. The writer proof checks the flag after the menu action for Cmd-Shift-M. |
| WATCH-06 | partly | Follow Tail anchors a reader at the end after a reload. Scrolling up cancels it. The writer proof checks the final size and distance to the bottom. |
| LOCK-01 | works | review refuses a dirty lock, saves and locks without reopening, accepts an external replacement, navigates both marks and blocks editor entry. |
| OUT-11 | partly | File > Print and Cmd-P use the light PDF at full width. The proof inspects the shared pages without calling a printer. A person must try the print panel. |
| OUT-12 | partly | The output proof exports through the palette and refuses an occupied name. read_pdf checks the link, bookmark and character bounds. paper.py compares tagged text and ordinary extraction separately. Five files differed in ordinary extraction. See pictures/print. |
| OUT-01 | works | The output proof chose HTML from the palette. html_export.py parsed the standalone light document, checked the local PNG and task states, rejected active markup and outside images, and preserved an occupied file. Formulas and diagrams use source text. |
| QL-04 | partly | preview builds the embedded extension and tests static RTF, no link or attachment attributes, binary rejection and a Quick Look reply in process. Finder, real sandbox enforcement and richer Markdown formatting remain untested. |
