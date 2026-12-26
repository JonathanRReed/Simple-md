# What comes next for the reader

State of 2026-12-26: `blood/app` opens files, scrolls, selects, copies, finds and follows links. This page is for whoever goes on.

## Build and check

| What | Command, from `blood/` |
|---|---|
| The app, into `build/SimpleMD Blood.app`, signed ad hoc, not installed | `app/build-app` |
| Open it | `open "build/SimpleMD Blood.app" --args "$PWD/app/proof/first.md"` |
| A page as a picture, without a window | `simplemd-blood --headless-render IN OUT --width N --height N --theme dark --scroll N --zoom N` |
| Play mouse, keys and menus without a window | `app/proof/run BINARY [FOLDER]`, compares with `app/proof/expected.txt`; the steps are explained in `app/drive.blood` |
| Page tests (through the Mac's queue) | `cd pkg/page && ./alone test -k 'page.'` |
| Check and lint | `./alone check`, `./alone lint` in `pkg/page`, `pkg/markdown`, `app` |

`BINARY` is `build/SimpleMD Blood.app/Contents/MacOS/simplemd-blood`. `SIMPLEMD_BLOOD_HOME` moves the settings to another folder; `--headless-drive` refuses to run without it. `./alone lint` in `app` also lists advice for `pkg/ui`, which is Blood's own code.

## What was checked, and what was not

- Checked by `proof/run`: open, resize, scroll by wheel, double click, drag, Copy, Copy as Markdown, hover address, a web link (recorded, not opened), an `#anchor`, a relative file with an anchor, Back, find with count and next.
- Checked by the 12 page tests: layout after random edits equals a fresh one, copied text for random ranges, copy as Markdown, finding, places under a point.
- Random edits: 4 runs of 5,500 through the queue. Three passed; one failed at edit 4,066. The fault is fixed and the page tests pass since, but the full 22,000 have not run again.
- `tools/light app/proof/window BINARY FOLDER` opens inactive windows behind other windows. It checks Cmd-O with a supplied result, Open Recent, the drop handler with a private pasteboard, the Finder delegate, Cmd-N and Cmd-T, right-click Copy and Copy Link, Cmd-C, Cmd-F, Quit with and without windows, the empty view and four file errors. It changes the app appearance and frame, compares the frame across runs and replaces a file above the reading place. The PNGs come from the window's Metal renderer.
- Check by hand on copies. Press Cmd-O and pick two files. Both should open in tabs.
- Use Finder's Open With and drag another file over the page. Each should open once.
- Right-click a link in a background window. Its menu should offer Copy Link for that window.
- Drag a window edge and move between tabs. The text should reflow under the title bar without flashing.
- Switch macOS appearance with Match System selected. Every window should follow.
- No number has been measured through the queue. Nothing here may be quoted as a result.

## Open, most important first

1. Do the five manual checks above.
2. Numbers through the queue against the targets: first readable frame 120 ms, 5 and 50 MB opened in 16 ms, scrolling 5 MB at 120 Hz with 0 dropped frames, 60 MB at rest, 0 processor use when idle, app under 30 MB. Method: `spikes/glass/RESULT.md`. Suspects: the math font (about 30 ms at its first use), Metal's memory, `Tree.open_at` in 50 MB, finding and copying very large selections.
3. VoiceOver: `Page.voices()` gives headings, links, lists, tables and pictures, but the app doesn't hand them to macOS. `pkg/ui` lacks roles for links, pictures and heading levels.
4. Hostile documents: deep nesting, huge tables, giant lines, broken pictures, picture bombs, `javascript:` links, scripts in HTML and SVG. The limits are written (`native/picture.m`, `raw.blood`, `Pane.follow`), the proof is not.
5. Proof pictures: 12 pages, light and dark, the old app on the left (`spikes/page/reference.ts`), and 6 kept in `pkg/page/pictures`. So far only a few single pages were looked at.
6. The table of all core Reader IDs in `FEATURES.md`: works, partly, missing.
7. Repeat the 20,000 random edits, and the test that scrolls in random steps.
8. Diagrams: merge the local branch `blood`, then `diagram.render(source, style, measure)`; `spikes/page/figures.blood` paints one. Use the page's font and colors. On an error or an unknown type show the source and one line that says why. Today the source shows with a label.
9. Outline from the headings.
10. Smaller: Look Up (`Mac.look_up` exists, no menu item), finding by pattern, sorting tables and copying them as TSV, an app icon, READMEs for `page`, `mactext` and `app`.

## Known faults

- A window always keeps a small empty page before its first document; it is never drawn.
- The scroll bar's length is an estimate until the blocks were seen. The text doesn't move, the knob may a little.
- A cell that ends in a character like `&amp;` in the last column still copies a line break when taken by itself.
- `<script>alert(1)</script>` leaves a lone `>` on the page (seen by the lead with `<details>` in the paragraph before).
- The limits of an integral stand too far from its sign.

## Decisions that must stay

- Places are byte offsets in the source; footnotes come after the end. Selection, matches and the reader's place are all kept that way.
- The scroll state is an entry and an offset in it, never a height from the top. That is why corrected estimates don't move the text.
- Edits go through `markdown.Changes` and block signatures, so one typed character lays out only its block. The editor builds on `edited.blood`.
- The document and its tree (`Paper`) are linear and stay outside the box that holds `Desk`. AppKit runs its own loop while an edge is dragged, and `live` may then use only the box; `Page.stretch` lays out what is there without the tree.
- Text is shaped once as whole paragraphs and drawn as prepared glyphs.
- Only the main thread uses `mactext.Native` and `Mac`. Workers may use `mactext.Pixels` and `Bell`, which are marked `shareable` because they keep nothing between calls.
- Nothing is fetched. Only `http`, `https` and `mailto` go to the browser, after a click.
- Files are watched by system events and read with `store.open`, not `store.watch`, which would keep a second copy.
- The app registers for Markdown with rank `None`, so it never becomes the default.
- Mac code: `app/native/app.m` 473 lines, `pkg/mactext/native` 687 lines.
