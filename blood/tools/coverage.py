"""Map reviewed Blood evidence to old checks. Never infer coverage from matching words."""
from collections import Counter
from pathlib import Path
import re
import sys

root = Path(__file__).resolve().parents[1]
path = root/'FEATURES.md'
proofs = {}

def map_checks(state, source, ids, note=''):
    assert (root/source).is_file(), source
    for key in ids.split():
        assert key not in proofs, key
        proofs[key] = state, f'`blood/{source}`' + (note if note.startswith((',', '.')) else ' '+note if note else '')

def works(source, ids):
    map_checks('works',source,ids)

def partly(source, ids, note=''):
    map_checks('partly',source,ids,note)

# These checks supersede or supplement the original core tables.
partly('app/proof/tab_strip.py','TAB-34','Line-wheel scrolling moves the strip. Competing axes, page units and Control-wheel remain unchecked.')
partly('app/proof/tab_strip.py','TAB-63','Checks duplicate paths, the selected tab, captions and tooltips. Split file names and middle truncation at narrow widths remain open.')
partly('app/proof/tab_strip.py','TAB-114','Duplicate names include their distinguishing folders. app/proof/daily_tabs.py checks order. Dirty state and split positions are not checked together.')
partly('app/proof/tab_strip.py','TAB-135','Checks native selection and pin help. app/proof/daily_tabs.py checks Delete on the strip. Sidebar Delete, dirty announcements and pane position remain open.')
partly('app/proof/daily_tabs.py','TAB-65','Group close keeps pins and surviving tabs in order. Cancellation requires the unsaved-document workflow.')
partly('app/proof/daily_tabs.py','TAB-110','A lone document cannot split with itself. Two documents can split, but activating the second tab replaces the primary pane.')
partly('app/proof/daily_tabs.py','TAB-113','Last Tab toggles and drops a closed target. Switching only the focused reader does not update that history.')
partly('app/proof/mode_place.py','SIDE-12','120 mode transitions preserve position. Back navigation after a late image layout is untested.')
partly('app/proof/daily_menu.py','FMT-121','Native pin, review and link labels match. The reference also checks an updater label outside this build.')
partly('app/proof/daily_menu.py','FMT-123','All three editor layouts, Read and review lock are checked. Locked Source folding cannot be exercised because review lock prevents entering Source.')
works('app/proof/installed_fonts.py','CFG-105 CFG-106')
partly('app/proof/installed_fonts.py','CFG-131','System choices survive a failed listing. The 15-second cutoff, 16 MiB limit and locale ordering are not individually forced.')
map_checks('works','app/proof/type_roles.py','CFG-128 CFG-129',
           'Checks actual character advances across fi pairs, code row height, column width and the chosen face in Read and Live.')
works('app/proof/daily_images.py','READ-25')
works('app/proof/daily_config.py','CFG-92 CFG-148')
map_checks('works','pkg/page/mdx_tests.blood','MDX-33',
           'Checks source offsets after the math expression. app/proof/mdx_writing.py verifies rendered math and inert expressions.')
map_checks('works','pkg/page/fence_languages_tests.blood','READ-74',
           'The native label shapes literal text. app/proof/read_fences.py verifies that the tag never appears as HTML.')
map_checks('works','app/proof/find_read.py','FIND-06 FIND-36',
           'Injects deadline expiry after collection, matching and highlight creation, and the native failure code. app/search_tests.blood checks time and text limits.')
works('app/proof/daily_display.py','VIM-12 VIM-14')
map_checks('works','app/spelling_tests.blood','SPELL-17',
           'Tests the old spelling scope fixtures, including raw HTML children, frontmatter, labels and MDX. app/proof/daily_spelling.py checks native ranges.')
works('app/proof/daily_jumps.py','VIM-21')
works('app/proof/daily_vim_search.py','VIM-23')
works('app/proof/type_roles.py','CFG-127 CFG-145')
works('app/proof/daily_menu.py','CFG-147')
map_checks('works','app/proof/tab_layout.py','TAB-13 TAB-131',
           'Brackets the actual four-second hint and 80 ms reveal deadlines. Checks both six-point edges, keyboard reveal and Escape ordering.')
works('app/proof/daily_reader_focus.py','A11Y-04')
works('app/format_tests.blood','FMT-81')
works('pkg/page/fence_languages_tests.blood','SRC-59')
works('app/proof/daily_formulas.py','CFG-85')
map_checks('works','pkg/page/theme_tests.blood','MDX-13',
           'Both reading styles use the alert, syntax and background pairs checked by app/proof/themes.py for all eight palettes.')
map_checks('works','app/proof/daily_link_focus.py','NAV-11 NAV-12',
           'Read focus, hover restoration, Split and Live. app/links_tests.blood checks decoded folder-relative paths and retained fragments.')
works('app/proof/daily_context.py','CLIP-19 CLIP-47 CLIP-48')
partly('app/proof/daily_context.py','CLIP-20','The private board records the reveal request. Finder is not opened.')
partly('app/proof/daily_context.py','CLIP-22','The private board records the selection. The system definition panel is not opened.')
works('app/proof/daily_suggestions.py','SPELL-07 SPELL-10 SPELL-11')
partly('app/proof/daily_suggestions.py','SPELL-12','The menu exposes Add to Dictionary. Learning is disabled in test sessions.')
map_checks('works','app/proof/daily_suggestions.py','SPELL-14',
           'Checks spelling actions. app/proof/daily_context.py checks native link, image and editing actions.')
works('app/proof/daily_panes.py','SIDE-08')
map_checks('works','pkg/page/page_tests.blood','SIDE-10',
           'Line 18000 returns to the same offset with at most 16 mounted blocks. app/proof/side_keys.py checks both scroll directions.')
works('app/proof/daily_mdx.py','MDX-24 MDX-29')
map_checks('works','pkg/markdown/mdx_tests.blood','MDX-42',
           'Checks completed ranges and failure offsets. app/proof/daily_mdx.py verifies escaped failing source for the same eight inputs.')
map_checks('works','app/proof/daily_mdx_repair.py','MDX-54',
           'Read and Live reject task changes until repair. Source still edits the intact Markdown, as in mdx_writing.py.')
partly('app/proof/daily_mdx_repair.py','SIDE-16','Split preserves the source and clears a visible MDX diagnostic after repair. An internal renderer failure has not been injected.')
partly('app/proof/daily_mdx_repair.py','LIVE-37','Live explains an incomplete JSX tag at the affected line. There is no large-file fallback notice or test for a failed syntax check.')
works('pkg/page/theme_tests.blood','CFG-140 CFG-141 CFG-142 CFG-143 CFG-144')
works('app/proof/daily_operators.py','VIM-17 VIM-18 VIM-20')
works('app/proof/daily_motions.py','VIM-13')
works('app/proof/daily_gallery.py','READ-117')
map_checks('works','app/proof/daily_gallery.py','READ-118',
           'Failed decode keeps the texture. app/notes_tests.blood checks the pixel cap and retry policy.')
map_checks('works','app/proof/daily_palette.py','A11Y-01 A11Y-15',
           'Palette and Open Quickly render on the first frame and retain typing after Tab and Shift-Tab. `blood/app/proof/daily_shortcuts.py` checks the palette shortcut.')
works('app/proof/native_controls.py','TAB-89')
map_checks('works','app/proof/daily_palette.py','TAB-31 TAB-125',
           'Checks table eligibility and shortcuts in all three editors. `blood/app/picker_tests.blood` compares labels and key equivalents with the menu book and excludes native roles.')
partly('app/proof/daily_palette.py','TAB-126',
       'Open tabs precede recents and commands. Banner actions are not represented in the palette.')
map_checks('works','pkg/page/live_work_tests.blood','LIVE-26',
           'One changed destination rebuilds one layout. The unrelated picture and table retain their destinations.')
map_checks('works','app/proof/daily_notes.py','READ-116',
           'Selection and Copy, single math source and the 360-unit ellipsis. `blood/app/notes_tests.blood` checks the 500-unit input limit before collapsing spaces.')
works('pkg/page/summary_tests.blood','READ-95')
works('app/proof/daily_destinations.py','NAV-51')
map_checks('works','app/proof/daily_pagination.py','OUT-43',
           'Measures link underlines on the PDF and excludes hidden metadata. `blood/app/proof/daily_paper.py` checks the sheet without screen controls.')
map_checks('works','app/proof/daily_pagination.py','OUT-44',
           'Checks the final two code lines together. `blood/pkg/page/print_tests.blood` checks heading and paragraph break decisions.')
map_checks('works','app/proof/daily_pagination.py','OUT-45',
           'Wrapped cells and code stay within the printable area. `blood/app/proof/output_words.py` checks multipage text and repeated headers.')
map_checks('works','app/proof/daily_pagination.py','OUT-46',
           'Each table row and picture fits one sheet. `blood/app/proof/daily_paper.py` checks a diagram on both paper sizes.')
map_checks('works','app/proof/daily_pagination.py','OUT-56',
           'Measures both image dimensions in Letter and A4 PDFs. `blood/app/config_tests.blood` checks invalid locale fallback.')
works('app/proof/daily_paper.py','READ-48')
partly('app/proof/daily_mac_keys.py','SRC-54 FMT-111',
       'Checks Mac letter bindings, grapheme deletion, selections and Option line edits. Control-arrow syntax jumps and every app shortcut collision remain open.')
map_checks('works','app/proof/daily_mac_keys.py','VIM-04 VIM-08',
           'Normal commands and unmapped keys, Insert list continuation, indentation and table traversal. `blood/app/proof/vim-window` checks native mode changes.')
partly('app/proof/daily_mac_keys.py','VIM-09','Enter advances a line and unused Control keys do not edit. Native Option and IME routing remain open.')
map_checks('works','app/proof/daily_margin.py','SRC-50',
           'The native Find bar is at the top with 64 points of clearance in both directions. `blood/app/proof/selection_keys.py` checks multiple selections.')
map_checks('works','app/proof/daily_fragments.py','NAV-57',
           '`blood/app/copying_tests.blood` checks path escaping. `blood/app/proof/native_controls.py` copies a repository heading through AppKit.')
works('app/copying_tests.blood','CLIP-49')
works('app/proof/daily_copy.py','CLIP-09 CLIP-10 CLIP-25')
works('app/copying_tests.blood','CLIP-27 CLIP-29 CLIP-30')
works('app/proof/daily_paste.py','FMT-124')
works('app/proof/daily_tables.py','FMT-77 FMT-79')
map_checks('works','app/proof/daily_boundaries.py','READ-86',
           'Checks 42 combinations of fold limits, protected paste, outline and Live definitions through 60,000 characters.')
partly('pkg/markdown/edits_tests.blood','READ-88',
       'The incremental boundary matches a new parse after 1,500 edits. No line-read counter covers ordinary typing.')
map_checks('works','app/proof/daily_changes.py','SRC-42',
           'Both editor-text fixtures run 600 seeded choices each, in batches of 50. Edits use complete Unicode scalars and line endings.')
works('app/proof/daily_image_edit.py','LIVE-05 SRC-21')
works('pkg/page/live_tests.blood','LIVE-32 READ-90')
partly('pkg/page/live_work_tests.blood','LIVE-14',
       'End-of-word insertions before a note rebuild only the edited paragraph and match a fresh parse. HTML regions and MDX still use broader refreshes.')
partly('pkg/page/live_work_tests.blood','LIVE-16',
       'One paragraph layout per key in 25k, 100k and 240k fixtures. Parser tree visits and the cost of reaching a deep segment remain unmeasured.')
works('app/proof/daily_pins.py','TAB-107')
map_checks('works','app/proof/tab_strip.py','TAB-05 TAB-06',
           '`blood/app/native/test_tabs.inc` checks the shared 18-point action slot and 27-point window drag area.')
partly('app/proof/tab_strip.py','TAB-07','Rows measure 28 points. AppKit supplies a 32-point title bar on this Mac.')
map_checks('works','app/proof/daily_spelling.py','SPELL-01 SPELL-13',
           'The Mac checker returns only the prose range in Source and Live. This checks eligibility, not the drawing of underlines.')
works('app/proof/daily_sidebar.py','TAB-15 CFG-51 CFG-52')
map_checks('works','app/proof/daily_sidebar.py','TAB-116 TAB-134 CFG-50',
           '`blood/app/proof/native_controls.py` checks the native strip, labels and folder command visibility.')
map_checks('works','app/config_tests.blood','CFG-62',
           '`blood/app/proof/daily_sidebar.py` checks the saved width, collapse and limits after restart.')
works('app/proof/daily_find_focus.py','FIND-18 FIND-19')
works('app/proof/daily_alias.py','TAB-17')
works('app/proof/daily_tabs.py','TAB-98')
map_checks('works','app/format_tests.blood','FMT-110','Mac menu IDs and shortcuts are unique apart from the two key equivalents of Zoom In.')
map_checks('works','app/proof/daily_layout.py','FMT-122',
           'Checks both defaults, menu state and toggles. `blood/app/format_tests.blood` checks View placement.')
works('app/proof/daily_modes.py','CFG-47')
map_checks('works','app/proof/daily_git.py','SRC-52',
           'All five names stay wrapped without numbers. `blood/pkg/page/source_tests.blood` checks the ink on Markdown syntax.')
works('app/proof/daily_frames.py','SRC-20 SRC-22 LIVE-09 LIVE-34 LIVE-35 LIVE-38')
map_checks('works','app/proof/daily_search_limits.py','FIND-05',
           '`blood/app/search_tests.blood` checks the budget in UTF-16 units plus 16 per rendered block, text run and object.')
partly('app/search_tests.blood','FIND-35','Searching starts at 150 ms of pending Read regex work. Editor recount timing remains open.')
works('app/proof/daily_patterns.py','FIND-25')
works('app/proof/daily_zoom.py','CFG-19 CFG-114')
works('app/proof/daily_counts.py','READ-105 NAV-55')
works('app/proof/daily_footnotes.py','FMT-83 FMT-87')
map_checks('works','app/proof/daily_images.py','LIVE-17 LIVE-21',
           'The viewer shows multiline titles from quoted and list definitions. `blood/pkg/page/live_tests.blood` checks the table addresses and titles.')
works('app/proof/daily_modal.py','VIM-10')
works('pkg/page/summary_tests.blood','READ-93')
works('pkg/page/live_tests.blood','LIVE-22')
works('app/proof/daily_labels.py','CLIP-44')
works('app/proof/daily_clicks.py','LIVE-06 LIVE-07 SRC-19 SRC-25')
works('app/proof/daily_images.py','LIVE-08')
works('app/mdx_ranges_tests.blood','MDX-34 MDX-40')
works('app/proof/daily_mdx.py','MDX-23 MDX-26')
works('app/proof/clipboard_parity.py','CLIP-45')
map_checks('works','pkg/page/live_tests.blood','CFG-84',
           'Read and Live extract the same formula for three inline delimiters and a display block. Double dollars use display styling even within a sentence.')
works('app/proof/daily_lines.py','FMT-98')
works('app/proof/daily_lines.py','SRC-34 FMT-58 FMT-103 FMT-107 FMT-108 FMT-113 FMT-116 FMT-118')
map_checks('works','app/proof/daily_lines.py','FMT-01',
           'Checks exact bytes after undo and protected selections. `blood/app/proof/writing_parity.py` checks redo and caret positions.')
works('pkg/session/commands_tests.blood','FMT-109')
map_checks('works','app/proof/daily_history.py','SRC-36 SRC-37',
           'Tab switches retain the BOM, mixed endings and undo/redo. The newest edits survive 80 separate 25,000-byte pastes.')
works('app/proof/daily_widgets.py','LIVE-20 LIVE-27')
works('pkg/page/live_tests.blood','LIVE-28')
works('app/proof/daily_emphasis.py','FMT-55 FMT-57')
works('app/proof/live_numbers.py','LIVE-04')
works('app/proof/daily_static.py','READ-98 CFG-90')
map_checks('works','app/proof/daily_static.py','GH-33',
           'Checks every formula at 1,600 and 6,400 pairs. Timing covers the full export.')
partly('app/proof/daily_static.py','MDX-27',
       'The child text and emphasis survive without className or event handlers. Details becomes an aside.')
map_checks('works','app/mdx_ranges_tests.blood','MDX-47',
           'The outer range spans nested children through the closing tag. Plain Markdown has no MDX ranges.')
works('app/proof/daily_tasks.py','FMT-82 FMT-84 FMT-85 FMT-88 FMT-89')
map_checks('partly','pkg/page/READER.md','READ-06',', `blood/pkg/diagram/families_tests.blood`, `blood/pkg/diagram/solver_tests.blood`')
map_checks('works','pkg/page/summary_tests.blood','READ-45','checks "reader statistics count visible characters" and "prose counts static HTML and MDX children"')
works('app/proof/github.py','GH-05 GH-06 GH-07 GH-26 GH-32')
works('app/proof/github_articles.py','GH-08 GH-10 GH-11')
partly('app/proof/github.py','GH-09 GH-12')
works('app/proof/find_highlights.py','FIND-26 FIND-32')
works('app/proof/find_read.py','FIND-04 FIND-07 FIND-09 FIND-11 FIND-20 FIND-21 FIND-22 FIND-23 FIND-24 FIND-29 FIND-30')
works('app/proof/patterns','FIND-12 FIND-14 FIND-27 FIND-40')
map_checks('works','app/proof/source_native.py','FIND-16','replaces the current match and checks undo.')
map_checks('works','app/outline_tests.blood','NAV-02 NAV-03 NAV-04 NAV-18 NAV-27 NAV-28 NAV-34 NAV-35 NAV-36 NAV-38','and `blood/app/proof/outline_levels.py`')
map_checks('works','app/proof/nav_read.py','NAV-06 NAV-07 NAV-10 NAV-17 NAV-19 NAV-20 NAV-21 NAV-22 NAV-29','uses the keyboard outline beside the rail, footer task counts, editor lines and closed disclosures.')
works('app/proof/routes.py','NAV-08 NAV-53')
works('app/picker_tests.blood','NAV-32 NAV-33 NAV-37')
works('pkg/page/summary_tests.blood','NAV-39 NAV-40 NAV-41 NAV-42 NAV-43 NAV-44 NAV-45 NAV-46')
works('app/proof/daily_navigation.py','NAV-52 TAB-100 TAB-112')
map_checks('works','app/proof/tab_daily.py','TAB-01 TAB-02 TAB-03 TAB-04 TAB-14 TAB-24 TAB-25 TAB-27 TAB-28 TAB-35 TAB-36 TAB-37 TAB-38 TAB-43 TAB-44 TAB-45 TAB-46 TAB-47 TAB-49 TAB-50 TAB-51 TAB-52 TAB-53 TAB-101 TAB-105 TAB-106 TAB-122 TAB-123','checks the native strip, menu actions, actual shortcut dispatch and the private clipboard.')
map_checks('works','app/proof/routes.py','TAB-19 TAB-20 TAB-21 TAB-109 TAB-128','checks order, surviving paths and pin protection. The horizontal strip offers Close Tabs to the Right.')
map_checks('works','app/proof/tab_panes.py','TAB-29 TAB-30 TAB-32 TAB-33 TAB-118 TAB-120','checks both readers, divider geometry and Toggle Task in Read.')
map_checks('works','app/proof/cli.py','TAB-91','checks Source for COMMIT_EDITMSG and line targets.')
map_checks('works','app/proof/tab_daily.py','TAB-99','leaves a pin for the next tab and keeps the last pin.')
works('app/tabs_tests.blood','TAB-108')
map_checks('works','app/proof/pin_paths.py','TAB-137','checks 100 distinct absolute paths through Open Quickly.')
map_checks('works','app/config_tests.blood','CFG-40 CFG-41','and `blood/app/proof/type_roles.py` in Source and Side by Side')
works('app/proof/source_native.py','SRC-01 SRC-02 SRC-03 SRC-15 SRC-18 SRC-33 SRC-48 SRC-53')
works('app/proof/source_keys.py','SRC-05 SRC-10 SRC-11 SRC-12 SRC-13 SRC-14 SRC-16 SRC-17 SRC-26 SRC-27 SRC-28 SRC-29 SRC-30 SRC-31 SRC-38 SRC-39 SRC-43 SRC-44 SRC-51')
works('app/proof/mode_place.py','SRC-41')
works('pkg/page/fold_tests.blood','SRC-47')
map_checks('works','app/proof/side_keys.py','SIDE-02 SIDE-06 SIDE-07 SIDE-13','checks both directions, four-point keyboard steps, Home, limits and focus release.')
map_checks('works','app/proof/side-editor','SIDE-14 SIDE-15','checks restart and double-click.')
map_checks('partly','app/proof/review','LOCK-03','. Conflict Save As needs a save proof.')
map_checks('works','app/proof/review_keys.py','LOCK-04 LOCK-13 LOCK-15','and `blood/app/proof/paths.py` check relayed opens, task refusal, Follow Tail and Tasks.')
map_checks('works','app/proof/follow_save.py','LOCK-08','clicks Unlock Tab in the footer.')
map_checks('works','app/proof/locked.py','LOCK-09 LOCK-10 LOCK-17','invokes the native menu, checks disabled commands and reopens after close.')
works('app/proof/link_limits.py','LINK-06 LINK-09 LINK-17')
works('app/links_tests.blood','LINK-10 LINK-11')
partly('app/proof/link_limits.py','LINK-18')
works('app/proof/cli.py','CLI-01 CLI-02 CLI-03 CLI-04 CLI-05 CLI-06 CLI-07 CLI-08 CLI-09 CLI-10 CLI-11 CLI-12 CLI-13 CLI-14 CLI-15 CLI-16 CLI-18 CLI-19 CLI-20 CLI-21 CLI-22 CLI-23 CLI-24 CLI-25 CLI-77 CLI-78 CLI-80 CLI-90 CLI-91 CLI-112 CLI-132 CLI-133 CLI-135')
works('app/proof/cli_export.py','CLI-44 CLI-45 CLI-46 CLI-47 CLI-48 CLI-49 CLI-50')
partly('app/proof/cli.py','CLI-79 CLI-145')
map_checks('works','app/proof/cli.py','CLI-129 CLI-130 CLI-131 CLI-134','and `blood/app/proof/cli_export.py`')
works('app/proof/vim-window','VIM-01 VIM-03 VIM-06 VIM-07 VIM-26')
map_checks('works','app/proof/vim.py','VIM-02','and `blood/app/proof/vim.tsv`')
map_checks('partly','app/proof/vim.py','VIM-11 VIM-22','and `blood/app/proof/vim.tsv`')

works('app/proof/tab_panes.py','TAB-26')
works('app/proof/tab_layout.py','TAB-10 TAB-117')
map_checks('works','app/proof/tab_layout.py','TAB-11 TAB-12','The sidebar shares the Files and Outline width limits and resets to their default on double click.')
map_checks('works','app/proof/tab_layout.py','TAB-115 TAB-136','and `blood/app/proof/tab_keys.py` check both orientations.')
map_checks('partly','app/proof/tab_daily.py','TAB-129','The native menu targets an inactive tab and disables Copy Path on untitled tabs. Move and Duplicate need file tests.')
works('app/proof/native_controls.py','TAB-119 FIND-13 FIND-34 NAV-14 NAV-23 NAV-24')
works('app/proof/native_controls.py','TAB-139 TAB-104 APP-29 APP-30 APP-75 APP-14')
map_checks('works','app/proof/native_controls.py','NAV-13','The outline menu and shortcut copy the chosen heading without adding buttons to the page.')
works('app/proof/find_board.py','FIND-37 FIND-38 FIND-39')
map_checks('works','app/proof/selection_keys.py','SRC-35 SRC-55','and `blood/app/proof/native_controls.py` check mixed cursors, shortcut dispatch and both histories.')
map_checks('works','app/proof/selection_keys.py','LOCK-05','Review mode folds and unfolds sections without opening a writable editor.')
map_checks('works','app/proof/selection_keys.py','FIND-28','and `blood/app/proof/source_native.py` reveal the match in Read and Source.')
map_checks('partly','app/proof/selection_keys.py','SRC-46','Review mode folds in Read. The source editor remains unavailable under lock.')
works('app/proof/nav_controls.py','NAV-48 NAV-54 NAV-56')
works('pkg/page/fence_languages_tests.blood','SRC-56 SRC-57 SRC-58 SRC-60')
map_checks('works','app/proof/commands.py','TAB-54 TAB-55 TAB-56 TAB-57 TAB-58 TAB-60 TAB-61 TAB-62','checks the AppKit selector and shortcut without changing other windows.')
works('app/proof/nav_controls.py','NAV-05')
map_checks('works','app/proof/nav_controls.py','NAV-49 NAV-50','The rail uses native wheel deltas and supports proportional jumps, scrubbing and Escape to cancel.')
map_checks('works','app/proof/side_keys.py','SIDE-03 SIDE-04 SIDE-05 SIDE-09','Both formats update in the first event loop turn without a separate preview timer.')
works('app/proof/clipboard_parity.py','SRC-40')
works('app/proof/daily_edges.py','SRC-32 SRC-45 PERF-85 LIVE-03 LIVE-18 MDX-16 MDX-17')
works('app/proof/daily_navigation.py','TAB-127 NAV-25 FIND-31 READ-103')
works('app/proof/daily_metadata.py','READ-91')
works('app/proof/daily_shortcuts.py','READ-60')
map_checks('works','app/proof/daily_navigation.py','TAB-138',
           'and `blood/app/proof/daily_shortcuts.py` check keyboard navigation and native palette dispatch.')
works('app/proof/native_controls.py','FMT-18 FMT-33')
works('app/proof/routes.py','APP-15 APP-16')
map_checks('partly','app/proof/themes.py','NAV-26 NAV-47','Eight palettes pass contrast checks. Rendered labels and forced colors need verification.')
works('app/proof/native_controls.py','FIND-33')
map_checks('works','app/live_tests.blood','PERF-35','compares the incremental token stream against a fresh parse after seeded edits and undo.')
for book in ['READER','EDITOR']:
    doc = f'pkg/page/{book}.md'
    for key,state in re.findall(r'^\| ([A-Z0-9]+-\d+) \| (works|partly|missing) \|', (root/doc).read_text(),re.M):
        if key not in proofs:
            map_checks(state,doc,key)

works('app/config_tests.blood','CFG-04 CFG-05 CFG-06 CFG-07 CFG-08 CFG-09 CFG-11 CFG-12 CFG-25 CFG-26 CFG-27 CFG-64 CFG-72')
works('app/proof/settings.py','CFG-10 CFG-15 CFG-21 CFG-22 CFG-28 CFG-30 CFG-58 CFG-63')
partly('app/proof/settings.py','CFG-01 CFG-03 CFG-17 CFG-46 CFG-135 CFG-138')
partly('app/proof/typography','CFG-115')
partly('app/proof/themes.py','CFG-108')
works('app/proof/links','LINK-02 LINK-03 LINK-04')
works('app/links_tests.blood','LINK-07')
partly('app/links_tests.blood','LINK-05 LINK-08 LINK-16')
partly('app/proof/links','LINK-14 LINK-15 LINK-19')
works('app/proof/mdx','MDX-09 MDX-10 MDX-14')
works('app/proof/mdx_output.py','MDX-02 MDX-03 MDX-04 MDX-05')
partly('app/proof/mdx_output.py','MDX-51')
works('app/proof/daily_commands.py','NAV-30 READ-89 MDX-08 MDX-21 SRC-23 FMT-51 FMT-60 FMT-61 VIM-05 VIM-16')
works('pkg/markdown/mdx_compare','MDX-11')
works('pkg/page/change_tests.blood','WATCH-02')
works('app/proof/review','LOCK-02')

partly('app/proof/picker','A11Y-03')

partly('app/proof/hostile.py','READ-71 READ-72')
works('pkg/page/summary_tests.blood','READ-49')

partly('pkg/diagram/diagram_tests.blood','READ-107')
partly('pkg/markdown/extras_tests.blood','GH-18 GH-21')
works('pkg/markdown/extras_tests.blood','GH-02')
works('pkg/session/commands_tests.blood','SPELL-02 SPELL-04 SPELL-05')

partly('pkg/store/open_tests.blood','SAVE-04')
partly('pkg/store/save_tests.blood','SAVE-01 SAVE-29 SAVE-63 SAVE-95 SAVE-115 SAVE-122 SAVE-191')
works('pkg/store/save_tests.blood','SAVE-114')
works('pkg/store/merge_tests.blood','SAVE-207 SAVE-208 SAVE-209 SAVE-210 SAVE-211 SAVE-212')
partly('pkg/store/merge_tests.blood','SAVE-213')
partly('pkg/store/model_tests.blood','SAVE-21 SAVE-22 SAVE-23 SAVE-24 SAVE-55 SAVE-109 SAVE-188')
partly('pkg/session/session_tests.blood','SAVE-16 SAVE-42 SAVE-60 SAVE-66 SAVE-117')
partly('app/proof/actions','SAVE-76')
partly('app/proof/writer.py','SAVE-119')
works('pkg/page/NUMBERS.md','PERF-04 PERF-07')
partly('pkg/page/NUMBERS.md','PERF-01 PERF-02 PERF-03 PERF-08')

works('app/proof/writing_parity.py','FMT-02 FMT-03 FMT-04 FMT-05 FMT-06 FMT-08 FMT-09 FMT-11 FMT-12 FMT-13 FMT-16 FMT-17 FMT-20 FMT-21 FMT-22 FMT-23 FMT-24 FMT-25 FMT-26 FMT-27 FMT-28 FMT-29 FMT-31 FMT-32 FMT-34 FMT-35 FMT-36 FMT-37 FMT-38 FMT-39 FMT-40 FMT-41 FMT-42 FMT-43 FMT-44 FMT-45 FMT-48 FMT-49 FMT-50 FMT-52 FMT-53 FMT-54 FMT-56 FMT-59 FMT-62 FMT-63 FMT-64 FMT-65 FMT-66 FMT-67 FMT-68 FMT-69 FMT-70 FMT-71 FMT-72 FMT-73 FMT-74 FMT-75 FMT-76 FMT-78 FMT-86 FMT-90 FMT-91 FMT-92 FMT-93 FMT-94 FMT-95 FMT-96 FMT-97 FMT-100 FMT-101 FMT-102 FMT-104 FMT-105 FMT-106 FMT-114 FMT-115 FMT-117 FMT-119 FMT-120')

works('app/proof/clipboard_parity.py','CLIP-02 CLIP-06 CLIP-07 CLIP-08 CLIP-11 CLIP-21 CLIP-24 CLIP-42 CLIP-46')
works('app/copying_tests.blood','CLIP-04 CLIP-05 CLIP-26 CLIP-28 CLIP-31 CLIP-32 CLIP-33 CLIP-34 CLIP-35 CLIP-36')

works('app/spelling_tests.blood','SPELL-03 SPELL-06 SPELL-08 SPELL-09 SPELL-15 SPELL-18')

works('app/proof/github_writing.py','GH-14 GH-15 GH-16 GH-17 GH-19 GH-22 GH-24 GH-25 GH-27 GH-28 GH-29')
map_checks('partly','app/proof/github_writing.py','GH-13','External addresses pass. Export drops local hrefs.')
map_checks('partly','app/proof/github_writing.py','GH-20','Footnote order and repeated backlinks pass. Local links need a separate check.')
map_checks('partly','app/proof/github_writing.py','GH-23','Paired emphasis stays in TeX. Crossing emphasis still fails.')
works('pkg/page/chart_tests.blood','GH-31')
map_checks('works','pkg/page/select_tests.blood','GH-30','Native pages keep document-specific note offsets separate from heading fragments.')

works('app/mdx_ranges_tests.blood','MDX-22 MDX-25 MDX-31 MDX-35 MDX-36 MDX-37 MDX-38 MDX-39 MDX-41 MDX-43 MDX-44 MDX-45 MDX-46 MDX-48')
works('app/proof/mdx_writing.py','MDX-18 MDX-19 MDX-28 MDX-30 MDX-32 MDX-52 MDX-53')
works('pkg/page/live_tests.blood','MDX-20')
works('app/spelling_tests.blood','MDX-50')

works('pkg/page/source_tests.blood','LIVE-01')
works('pkg/page/grid_tests.blood','LIVE-10 LIVE-19')
works('pkg/page/live_tests.blood','LIVE-24 LIVE-29 LIVE-30 LIVE-31 LIVE-33 LIVE-36')
works('app/live_tests.blood','LIVE-13 LIVE-15 LIVE-23')
map_checks('works','app/live_tests.blood','LIVE-02 LIVE-11','Live keeps rendering visible blocks above the old cutoff. The first and last rows reveal source through 500,000 UTF-16 units.')
works('app/config_tests.blood','OUT-14 CFG-86')
works('app/proof/export_details.py','OUT-02 OUT-05 OUT-24 OUT-27 OUT-28')
partly('app/proof/export_details.py','OUT-35',
       'Counts aliases once. Repeated occurrences still encode separately.')
works('app/proof/cli_export.py','OUT-25')
works('app/proof/finished_file.py','READ-64 OUT-52 OUT-19 OUT-21')
partly('app/proof/finished_file.py','OUT-15 OUT-16 OUT-17 OUT-20 OUT-22 OUT-53',
       'Each modal export prepares a fresh file. The private pasteboard test stops before a Finder drop.')
partly('app/proof/finished_file.py','OUT-48',
       'Checks both error buttons. The test cancels without a live retry.')
partly('app/proof/finished_file.py','OUT-57',
       'Checks the suggested name and source folder. Finder and the live save panel remain untested.')
works('app/proof/picture_choices.py','READ-09 READ-10 READ-121 OUT-50')
works('pkg/page/pictures_tests.blood','SEC-64')
partly('app/proof/picture_choices.py','OUT-03 OUT-34',
       'Embeds the chosen local raster. The exported page has no live source list.')
partly('app/proof/picture_choices.py','SEC-15 SEC-16 SEC-42',
       'Checks picture containment in the document folder. Project roots and link navigation need separate checks.')
works('app/config_tests.blood','CFG-94 CFG-136 CFG-149 CFG-150')
works('app/proof/watch_profile.py','CFG-14 CFG-68 CFG-83')
works('app/proof/settings.py','CFG-67')
partly('app/proof/profile_files.py','CFG-107',
       'Rejects a config of one million bytes. No legacy migration.')
partly('app/proof/watch_profile.py','CFG-69',
       'Tests a live atomic replacement. No forced edit during watch setup.')
partly('app/proof/themes.py','CFG-20',
       'Checks both extremes of the system selection tint. The reader focus color still comes from the theme.')
partly('app/proof/themes.py','CFG-111',
       'All eight palettes pass on page, code, table, button, selection, alert and search fills. Native control states remain unchecked.')
works('app/proof/image_budget.py','OUT-06')
works('app/proof/launch_limits.py','CLI-144 SEC-54')
partly('app/proof/launch_limits.py','CLI-36',
       'Rejects the pair. Neither option runs alone.')
works('pkg/page/table_tests.blood','A11Y-09 A11Y-14')
works('app/proof/table_keys.py','A11Y-10')
works('app/proof/settings_keys.py','CFG-23 CFG-120 CFG-121 CFG-151')
partly('app/proof/settings_keys.py','CFG-132',
       'Arrow keys, Home and End cycle the sections. A long error can scroll away.')
partly('app/proof/settings_keys.py','CFG-133',
       'Checks size, width and line height steps. Width and size round to integers. Depth has no stepper.')
partly('app/proof/settings_keys.py','CFG-137',
       'Invokes both config actions on a private board. No external launch or registration.')
partly('app/proof/settings_keys.py','CFG-119',
       'Escape returns from the native Settings window. No outside click test.')
works('app/proof/window_state.py','SEC-40')
partly('app/proof/window_state.py','APP-66',
       'Restores valid dimensions. Starts at 900 by 820. Off-screen placement needs a native check.')
partly('app/proof/window_state.py','CFG-134',
       'Checks saved zoom, geometry and section isolation. No default-app dismissal.')
partly('app/proof/launch_window.py','APP-12',
       'The drive accepts Quit after closing the last window. Background residency needs a normal launch.')

counts = Counter()
missing = Counter()
seen = set()
lines = path.read_text().splitlines()
for i,line in enumerate(lines):
    if not re.match(r'^\| [A-Z0-9]+-\d+ \|',line):
        continue
    key,description,old,plan,state = (s.strip() for s in line.strip('|').split('|'))
    if state=='not applicable: old internals':
        continue
    seen.add(key)
    plan,_,prior = plan.partition('<br>Blood: ')
    if description.startswith('later: other platform'):
        state,why = 'does not apply','Other platform'
    elif state!='missing' and '`blood/' in prior:
        why = prior  # The row's own evidence wins over the map.
        for name in re.findall(r'`blood/([^`]+)`',why):
            assert (root/name).exists(), (key,name)
    elif key in proofs:
        state,why = proofs[key]
    elif key.startswith('VIM-') and not prior:
        state,why = 'missing','No Vim command interpreter'
    else:
        # Retain explicit reasons for open rows without promoting them to evidence.
        reason = prior if state=='missing' and prior and '`' not in prior else 'No mapped proof'
        state,why = 'missing',reason
        missing[key.split('-')[0]] += 1
    counts[state] += 1
    lines[i] = f'| {key} | {description} | {old} | {plan}<br>Blood: {why} | {state} |'
assert not proofs.keys()-seen, proofs.keys()-seen
assert len(seen)==1813
result = '\n'.join(lines)+'\n'
if '--baseline-ids' in sys.argv:
    # Freeze the original inventory independently of the group table.
    # These are the ranges printed by --baseline-ids at df6da0ba.
    # Later per-ID proofs change current coverage, never group membership.
    baseline = """
READ 7-10 12 14-21 23-24 26-40 42-44 46-48 50 52-54 56 58-59 64-70 73-82 85-98 101 103-106 108-121
GH 5-12 14 19 22-33
MDX 13 16-21 27-28 30-33 39 43 47 50 52-54
FIND 4-7 9 11 13 16 18-40
NAV 2-5 7-8 10-14 17-18 20-51 53-58
TAB 1-21 23-24 26-30 32-39 43-45 49-63 65-75 77 79 83-84 87-120 122-141
CFG 13-14 18-20 23-24 29 31-39 42-45 48-57 59-62 65 68-71 73-82 86-107 109-110 112 114 116-117 119 123-133 136-137 139-146 149-151
SRC 1 3 5 10-23 25-32 35-39 41-52 54-60
SIDE 2-16
LIVE 2-11 14-22 24-38
FMT 2-6 8-13 16-17 20-29 31-32 34-45 48-79 81-85 87-124
CLIP 2 4-14 16-22 24-52
SAVE 2-3 5-6 9-13 15 17-20 25-28 30 33-40 43-54 57-59 61-62 64-65 67-69 72-75 77-94 96-108 110-111 116 118 120-121 123-130 136-187 189-190 192-206 214-227 229-231 233-239 241
WATCH 4-5 7-35 37-58 60-73 75-100
LOCK 5-17
OPEN 2-13 15-48 50-53 55-61 63 65-71 73-79
LINK 6 9-11 13 17-18
CLI 1-55 57-70 74 77-83 85-93 95-102 104-109 111-116 118-121 123 129-141 143-148
OUT 2-10 13-35 37-40 43-57
QL 1-3 5-16 18-24 26-31
SPELL 3 6-12 14-16 19-20
APP 1-8 10-30 32-35 38-40 42 45-53 55-56 58-81
A11Y 2 4-14 16-27
SEC 1-27 29-34 37-72
PERF 5-6 11 13-15 19 25-28 35 40 44 46-50 53-54 56 58 69-72 80 82-86 89-91 94 99-100 102 104 106-107 109-110
"""
    for row in baseline.strip().splitlines():
        prefix, *spans = row.split()
        for span in spans:
            ends = span.split('-')
            for number in range(int(ends[0]), int(ends[-1])+1):
                key = f'{prefix}-{number:02}'
                assert key in seen, key
                print(key)
    sys.exit(0)
if '--write' in sys.argv:
    path.write_text(result)
elif result!=path.read_text():
    sys.exit('Coverage changed. Review and run tools/coverage.py --write.')
print(dict(counts), 'unmapped',sum(missing.values()))
