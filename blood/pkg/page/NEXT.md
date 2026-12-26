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

## Guarded editor on t3/blood-the-editor

Code through 05da307. EDITOR.md covers all 42 core IDs. EDITOR-NUMBERS.md gives the exact measurement commands, timings, kill counts and limits. The app remains a reader unless the environment names a test folder. No signing or installation is needed.

### Try it on generated files

From `blood/`, run these commands to make an unsigned local binary. The compiler supplies the executable's usual link signature. Keep all generated input in the project.

```sh
mkdir -p build/tmp
export TMPDIR="$PWD/build/tmp/"
app/alone light build app.main --release -o simplemd-blood
cache="${SIMPLEMD_BLOOD_ROOT:-$HOME/.t3/projects/simple-md-blood}/cache/alone"
binary="$cache/$(printf %s "$PWD/app" | shasum | cut -c1-12)/simplemd-blood"
case_dir=$(mktemp -d "$PWD/build/try.XXXXXX")
cp app/proof/live.md "$case_dir/note.md"
SIMPLEMD_BLOOD_HOME="$case_dir/settings" SIMPLEMD_BLOOD_EDIT_ONLY="$case_dir" "$binary" "$case_dir/note.md"
```

Cmd-E switches between reading and editing. Cmd-Option-3 selects Source. Cmd-Option-1 selects Live Preview. Cmd-S saves and Cmd-Shift-S creates a file with an unused name. The File menu offers disk and draft choices on conflict. A document must have finished loading. A window refuses a file or resolved target outside the guard and refuses hard links.

The latest queued run built the app and ran 24 named native tests. The reader drive matched all 13 lines. The large-file, inactive reader and editor window proofs passed. No general clipboard, permission prompts or screen capture were used. Test input included real NSEvents and direct calls to the AppKit text client for marked text. The test checked the accessible value, undo, redo, formatting, mode switches, saving, a relative PNG reference, untitled recovery and a symlink leaving the guard. The checks used these commands through the queue, with `binary` and `TMPDIR` as above.

```sh
(cd pkg/session && ./alone test --engine native --release -k "page.Source" -k "page.Live" -k "session." -k "store.recovery replays" -k "store.a BOM change" -k "text.file BOM" -k "markdown.local open")
app/proof/run "$binary" "$PWD/build/tmp"
app/proof/large "$binary"
app/proof/window "$binary" "$PWD/build/tmp"
app/proof/editor "$binary"
```

The production app, text, store, Markdown, session and page passed check and lint. Use `app/alone check app` and `app/alone lint app`. Use `./alone check NAME` and `./alone lint NAME` in `pkg/session` for the others. Mac code in this pass added 111 net lines to `app/native/app.m`, now 607, and nine lines to `pkg/ui/mac/editor.inc`, now 115.

### How the editor fits together

- `Paper` owns the active session outside the Desk box. The old reader document and tree become empty when editing starts. `content()` and `syntax()` borrow the active document and tree. The Mac text mirror stays allocated but stops receiving input while reading.
- `Session.apply` is the edit path. A worker receives the save snapshot and file baseline by move. Another worker appends journal records in order. A poisoned journal retries with a new checkpoint after 100 ms, then 200 ms and so on up to 30 seconds. A resumed draft retains its old log until the replacement checkpoint is durable.
- `check_disk` sends the comparison to the file worker. `outside` retries a stale result. The UI only applies a current revision. The store records a BOM change as metadata in the same undo step. Older readers of the journal format cannot replay such records.
- `Page.edited_in_source` updates the index without shaping the hidden reader. Source caches visible paragraphs and caret stops. Live Preview keeps the reader layout and reshapes the affected row or rows when the caret touches a marker. The rendered reader remains the reference for surrounding geometry.

### What still blocks ordinary editing

Keep SIMPLEMD_BLOOD_EDIT_ONLY. The mixed random test does not yet include input method composition, scrolling, file saves and competing writers in one run. The kill and random proofs used different instrumented revisions. Run the complete matrix against one final candidate before reconsidering the guard.

1. The app creates one pair of session workers per process. A second window can read but cannot edit. Relaunch to edit another file. Startup resumes only one draft. An interruption during log replacement can leave two copies. Empty untitled logs and closing after a failed cleanup need attention.
2. Opening an editor still rereads and checkpoints a complete file before accepting input. A slow final flush can delay closing. Recovery and save failures need more choices. A changed volume, moved file and deleted file need distinct actions. There is no Duplicate or Move command.
3. Input needs real keyboard and VoiceOver trials. Check Japanese reconversion, accents, dictation, bidirectional selection, dragging text, visual up and down at viewport boundaries, and large marked replacements. Live Preview currently falls back to Source during composition and only publishes the active caret bounds. Source rebuilds provisional text for the whole document.
4. Check long URLs, nested styles, HTML, formulae and drawings at narrow widths. A marker can overlap other content, and the live hit map on a second wrapped row can differ from the painted text. Diagrams and pictures need more work. The calm walk only proves unaffected text baselines in three files.
5. Six key timing cases missed 2 ms. Profile the current paragraph, mirror and presentation separately. Replace All timing still excludes updating the Mac client and frame. See EDITOR.md for missing command cases. Spelling and side by side remain open. Folding, Vim and link checking are outside the task.
