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
- Checked by the page tests: layout after random edits equals a fresh one, copied text for random ranges, copy as Markdown, finding, places under a point.
- The queue ran 22,000 edits in four seeds and random scrolling. After adding chart and footnote checks, 15 passed, including one cached result.
- `tools/light app/proof/window BINARY FOLDER` opens inactive windows behind other windows. It checks Cmd-O with a supplied result, Open Recent, the drop handler with a private pasteboard, the Finder delegate, Cmd-N and Cmd-T, right-click Copy and Copy Link, Cmd-C, Cmd-F, Quit with and without windows, the empty view and four file errors. It changes the app appearance and frame, compares the frame across runs and replaces a file above the reading place. The PNGs come from the window's Metal renderer.
- `tools/light app/proof/large BINARY` verifies that the full file replaces a preview, restores a saved position and rejects a later zero byte.
- Check by hand on copies. Press Cmd-O and pick two files. Both should open in tabs.
- Use Finder's Open With and drag another file over the page. Each should open once.
- Right-click a link in a background window. Its menu should offer Copy Link for that window.
- Drag a window edge and move between tabs. The text should reflow under the title bar without flashing.
- Switch macOS appearance with Match System selected. Every window should follow.
- Core Reader coverage is in READER.md. All 54 IDs match FEATURES.md in order. There are 12 working, 18 partial and 24 missing.
- Run `~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 200 -- python3 app/proof/compare.py BINARY`. I reviewed 12 pairs in both themes. Six examples in pictures have the old app left and Blood right. I added space around display math and return links to repeated footnotes, then checked both again. The old app still aligns equation numbers better and gives syntax tokens more distinct colors.
- Run the same queue command with `app/proof/hostile.py`. At load 3.76, 2.80, 3.17 each generated file ran once. The seven processes took 0.13 to 0.29 seconds each, peak RSS 69,681,152 bytes. No process crashed and the loopback listener received no connection. HTML copy excluded script text and the javascript link reported rejection. This tests these inputs, not every execution or network path.

## Open, most important first

1. Do the five manual checks above.
2. See NUMBERS.md for the queue runs. Cold start, large document memory and literal zero idle CPU remain open. Check foreground presentation on a separate test machine.
3. Try VoiceOver speech by hand. The process reads its own AppKit tree in `app/proof/window`, including levels, links, list rows, cells and image alt text.
4. Smaller items include Look Up (`Mac.look_up` exists, no menu item), finding by pattern, sorting tables and copying them as TSV, an app icon, READMEs for `page`, `mactext` and `app`.

## Known faults

- A window always keeps a small empty page before its first document; it is never drawn.
- The scroll bar's length is an estimate until the blocks were seen. The text doesn't move, the knob stays under the pointer while dragged but can change on release.

- `a <script>alert(1)</script> b` in a paragraph shows `alert(1)` as text. Nothing runs, but GitHub drops it with its content.
- A diamond in a diagram shows a faint seam where its two triangles meet. The activation bar of a sequence is a cold gray on the warm page.

## Decisions that must stay

- Places are byte offsets in the source; footnotes come after the end. Selection, matches and the reader's place are all kept that way.
- The scroll state is an entry and an offset in it, never a height from the top. That is why corrected estimates don't move the text.
- Edits go through `markdown.Changes` and block signatures, so one typed character lays out only its block. The editor builds on `edited.blood`.
- The document and its tree (`Paper`) are linear and stay outside the box that holds `Desk`. AppKit runs its own loop while an edge is dragged, and `live` may then use only the box; `Page.stretch` lays out what is there without the tree.
- Text is shaped once as whole paragraphs and drawn as prepared glyphs.
- Only the main thread uses `mactext.Native` and `Mac`. Workers may use `mactext.Pixels`, `ChartInk` and `Bell`, which are marked `shareable` because they keep nothing between calls.
- Nothing is fetched. Only `http`, `https` and `mailto` go to the browser, after a click.
- Files are watched by system events and read with `store.open`, not `store.watch`, which would keep a second copy.
- The app registers for Markdown with rank `None`, so it never becomes the default.
- Mac code: `app/native/app.m` 496 lines, `app/native/chart.m` 90 lines, test only `app/native/measure.inc` 20 lines, `pkg/mactext/native` 687 lines.

## Editor checkpoint on t3/blood-the-editor

The window still reads files. Only the headless journal proof can edit. It requires `SIMPLEMD_BLOOD_EDIT_ONLY` to name a private directory ending in `/session-proof`. Keep the guard. The proof creates its own files there and never takes a document name. No Mac code changed.

- `e23c40a` fixes a recovery failure. Removing x between CR and LF joins them. Undo splits them again. Replay now replaces the whole break where necessary.
- `15d42c0` adds `pkg/session`. Give each open document its own `Workers`. Call `open` on an opening worker. Run `drain` and `save_files` concurrently. Use `Session.apply` for every edit and pass its delta and changes to `Page.edited`. Keep the session outside the Desk box.
- `18105c5` adds `--journal-probe`, `--journal-read` and `app/proof/kills.py`. The headless app types alternating ASCII and CJK characters. It creates a file after six characters and replaces it after fifteen. Each dot on stdout acknowledges one journal write. The supervisor kills the app and starts the same binary to recover the log.
- `6708f8f` fixes the caret after a deletion joins CR and LF. It adds the corpus, refusal and competing writer tests. Call `poll` with monotonic milliseconds at save deadlines and worker completions. Show `pending`, `log_error`, `state`, `failure` and `notice` separately. Stop input, call `flush`, join both workers and call `check_closed` before releasing the session. A failed flush needs a choice while the session is still open.

### What remains

Source comes next. Connect the Mac client and the page engine to the same session. Replace the reader's wholesale document reload with `outside` for stable samples. Recheck after a busy save. Add file identity and resolved path checks under the edit guard before allowing any window write. A window must never edit the initial partial read.

A changed BOM currently keeps both versions as a conflict. A second save request during a write returns false. The caller must retain that request. Recovery opens an unsaved copy because the log alone cannot establish the current disk baseline. The prior log stays on disk, so repeated recovery can produce duplicates. Startup discovery, journal failure recovery, stalled volumes, conflict choices, watcher events and quit still need app integration.

See EDITOR.md for all 42 IDs. Ten have partial evidence. The other 32 include folding, Vim and link checking, which are outside this task. No Source, Live Preview, command, split, accessibility, event, picture, line movement or editor frame measurements yet.

### Reproduce the checks

From `blood/pkg/session`, run `./alone check session`, `./alone lint session` and repeat for `store`. Run `./alone test --engine native --release -k 'session.' -k 'store.recovery replays' -k 'store.two private journals' -k 'store.refuse skipped'`. All 12 passed. The byte checks cover 41 corpus files and ten editable fixtures on copies. Five encoded fixtures refused editing. The random test runs 50,000 steps on each of four seeds. It compares plain text, tokens, selection boundaries and reader row geometry with the Even shaper. It undoes to empty and replays the journal. It does not drive the input method or modes.

From `blood`, run `app/alone check app`, `app/alone lint app` and `app/alone light build app.main --release -o simplemd-blood`. The binary lives in the mirror named by `app/alone`. Use that path as BINARY. The reader drive matched all 13 lines. Both a missing guard and a non-proof folder returned 2.

Run `~/.local/bin/mac-slot run --project Simple-md-Blood --gb 2 --limit 240 -- python3 app/proof/kills.py BINARY`. On 6708f8f the final run shared a 5 GB, 320 second queue job with the build, native tests and reader drive. Apple M4 Pro load was 4.66, 5.33, 4.35 before the kills. One run recovered all 13,528 acknowledged edits across 1,000 kills. This checks generated input through the app's session and store. A kill can lose pending edits. It does not simulate power failure or exercise the window.
