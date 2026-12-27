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
- `tools/light tools/when-free app/proof/window BINARY FOLDER` opens inactive windows behind other windows. It checks Cmd-O with a supplied result, Open Recent, the drop handler with a private pasteboard, the Finder delegate, Cmd-N and Cmd-T, right-click Copy and Copy Link, Cmd-C, Cmd-F, Quit with and without windows, the empty view and four file errors. It changes the app appearance and frame, compares the frame across runs and replaces a file above the reading place. The PNGs come from the window's Metal renderer.
- `tools/light app/proof/large BINARY` verifies that the full file replaces a preview, restores a saved position and rejects a later zero byte.
- Check by hand on copies. Press Cmd-O and pick two files. Both should open in tabs.
- Use Finder's Open With and drag another file over the page. Each should open once.
- Right-click a link in a background window. Its menu should offer Copy Link for that window.
- Drag a window edge and move between tabs. The text should reflow under the title bar without flashing.
- Switch macOS appearance with Match System selected. Every window should follow.
- Core Reader coverage is in READER.md. The table tracks all 54 IDs in FEATURES.md.
- Run `~/.local/bin/mac-slot run --project Simple-md-Blood --gb 3 --limit 200 -- python3 app/proof/compare.py BINARY`. I reviewed 12 pairs in both themes. Six examples in pictures have the old app left and Blood right. I added space around display math and return links to repeated footnotes, then checked both again. The old app still aligns equation numbers better and gives syntax tokens more distinct colors.
- Run the same queue command with `app/proof/hostile.py`. At load 3.76, 2.80, 3.17 each generated file ran once. The seven processes took 0.13 to 0.29 seconds each, peak RSS 69,681,152 bytes. No process crashed and the loopback listener received no connection. HTML copy excluded script text and the javascript link reported rejection. This tests these inputs, not every execution or network path.

## Open, most important first

1. Do the five manual checks above.
2. See NUMBERS.md for the queue runs. Cold start, large document memory and literal zero idle CPU remain open. Check foreground presentation on a separate test machine.
3. Try VoiceOver speech by hand. The process reads its own AppKit tree in `app/proof/window`, including levels, links, list rows, cells and image alt text.
4. Smaller items include Look Up (`Mac.look_up` exists, no menu item), sorting tables that span layout blocks, an app icon, READMEs for `page`, `mactext` and `app`.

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

## Editor on t3/blood-the-editor

Normal launches no longer need SIMPLEMD_BLOOD_EDIT_ONLY. The app opens in Read. Open a file directly, use Cmd-E to edit, or double-click editable text. A file reached by following Markdown stays read-only until the user explicitly opens it. Partial loads, damaged UTF-8, multiple hard links and unwritable files stay read-only. An untitled or recovered draft needs its own destination. The folder limit remains available. Drives without a test folder retain reader behavior.

### Build and try on copies

Use this setup from `blood/`. The settings, copies and recovery logs stay under the project.

```sh
mkdir -p build/tmp
export TMPDIR="$PWD/build/tmp/"
app/alone light build app.main --release -o simplemd-blood
cache="${SIMPLEMD_BLOOD_ROOT:-$HOME/.t3/projects/simple-md-blood}/cache/alone"
binary="$cache/$(printf %s "$PWD/app" | shasum | cut -c1-12)/simplemd-blood"
case_dir=$(mktemp -d "$PWD/build/try.XXXXXX")
cp app/proof/complex.md "$case_dir/note.md"
SIMPLEMD_BLOOD_HOME="$case_dir/settings" SIMPLEMD_BLOOD_EDIT_ONLY="$case_dir" "$binary" "$case_dir/note.md"
```

Cmd-Option-1 selects Live Preview, Cmd-Option-2 selects Side by Side and Cmd-Option-3 selects Source. Cmd-Option-F opens the editor search bar. Compare Versions in File shows both versions of a conflict. The editor settings remember line numbers and wrapping.

### Checks

Use the Mac queue for the following commands. See EDITOR-NUMBERS.md for reproducing timing, 20 documents, mixed operations, kills and the caret walk. EDITOR.md accounts for all 42 Editor IDs.

```sh
(cd pkg/session && ./alone test --engine native --release -k "session." -k "page.Source" -k "page.Live" -k "page.double click" -k "page.after random edits" -k "store.relocation" -k "store.image import" -k "store.recovery replays" -k "store.a BOM" -k "text.file BOM" -k "markdown.local open")
app/proof/run "$binary" "$PWD/build/tmp"
app/proof/large "$binary"
tools/when-free app/proof/window "$binary" "$PWD/build/tmp"
tools/when-free app/proof/editor "$binary"
tools/when-free app/proof/actions "$binary"
python3 -B app/proof/many.py "$binary"
tools/when-free python3 -B app/proof/open_policy.py
```

The normal policy proof substitutes an inactive window and scripted input in an isolated build. It keeps the regular file opening and authorization checks and uses no folder override. The window proofs use a private board, supplied panel results and real NSEvents. They compare the accessible value and files. No signing, installation, screen capture, disk images or permission requests.

The final run on b6df28f passed 38 selected tests, all three reader proofs, the editor window, actions, 20-file, open policy and caret checks. The 200,000-step and 1,000-kill reruns used 35e8408. The only later app change cleared stale messages on explicit Open. The app and the five portable packages passed check and lint. Run `app/alone check app` and `app/alone lint app`. From `pkg/session` use `./alone check NAME` and `./alone lint NAME` for text, store, markdown, page and session. The standalone C host table and Objective-C editor buffer tests also passed. The Mac additions include 124 lines in native/find.inc, 58 in native/review.inc, 58 in the UI editor buffer and four net lines in the UI client bridge. Native app.m has 607 lines. The test buffer has 28 lines and measure.inc has 29. The UI host table now grows within its 65,535 handle limit.

### Code and limits

- Each Paper owns its session, channels and journal. Two journal workers and two file workers serve all windows. Replies carry a unique document key. Only one batch at a time can hold a document's log. Failed journal writes start a fresh checkpoint after increasing delays. Close waits for the current revision. An ordinary save failure keeps that window open. Others can finish closing.
- After a slow save, Save As can run on the other file worker. A successful alternate advances the ticket so the late original cannot replace it. The test holds a receipt, without hanging a physical volume. Two indefinitely stalled workers can still exhaust the pool and an unreturning system call can delay process shutdown.
- Opening the editor rereads the file and makes a synchronous checkpoint. Close can reread the log and file. A crash during log replacement can leave two copies. Very large marked input still builds a provisional document. The image import uses a sibling file and can pause on slow storage.
- A user should try long typing sessions, right-to-left selection, Japanese reconversion, dictation, accents, drag behavior, real save panels, the conflict sheet, system spelling, narrow splits and VoiceOver. Source exposes visible rows. Live Preview publishes only the active caret bounds and uses Source during composition.
- The measured work before and during submission met the typing target after subtracting only the explicit offscreen GPU wait. Four finished frame cases still exceeded 2 ms. The 20-window graphics footprint is high. Next profile Metal target retention and glyph drawing. Replace All timing excludes the preview scan and display.
- Reader patterns operate within one displayed block. Editor regex replacements support numbered groups. The editor skips zero-length matches and declines overlong searches. Source folds headings, code blocks and frontmatter. See EDITOR.md for partial cases.

## Shared renderer and reader commands

The current ID list is in READER.md. Run `app/proof/start` through mac-slot
with 4 GB and 240 seconds. Use the release binary from the editor setup above
for `python3 -B app/proof/atlases.py BINARY`, `app/proof/picker BINARY`
and `python3 -B app/proof/writer.py BINARY`. Use mac-slot and a private TMPDIR.
A test stops if its window becomes active. Run the window proofs separately
from the interruption tests.

* Try Cmd-Shift-O with similar names open in two folders. Type part of a
  name, move with the arrow keys and press Return. Cmd-Shift-P lists commands.
  Try typing while editing, after composing Japanese, then with Find open.
  Check that the document never receives the query.
* Click the task count. Pick an entry, scroll, then choose Copy Section.
  Try the same in a file with setext headings and line endings from Windows.
* Open a saved file in Read and choose Lock for Review. Follow Tail should
  stay at the end during outside appends. Try scrolling away and Cmd-Shift-M.
  Check an atomic replacement and a deletion. Use Cmd-Option-Down and Cmd-Option-Up to visit changes. A short red line marks a deletion.
* Cover a window, edit its file in another app, then uncover it. Repeat with
  an image and a second display at a different scale. The inactive window
  proof treats only its selected window as visible. It cannot detect a flash
  on a real display.
* Headless pictures accept `--quick QUERY` with repeated `--tab PATH`,
  `--palette QUERY`, or `--previous OLD_FILE`. The old reference driver
  renders the article only. It has no command picker or live watch state.

The safety scripts are unchanged. The reader drive expects a different final
anchor offset because the word count now has a separate 32-point footer.
The app has 658 lines in native/app.m, 35 in native/picker.inc, 161 in
native/find.inc and 256 in native/paper.inc. This branch added one net
line to the Mac shell and left the Metal renderer unchanged.

## Finder preview

Run `app/proof/preview` from blood under mac-slot with 4 GB and 175 seconds.
It builds the unsigned app with BloodPreview.appex and calls the provider
in process. The 57 lines in app/native/preview/Preview.swift use Foundation
Markdown to produce static RTF. Only text and fonts go into the result.
The input stops at 512 KiB. No JavaScript, web view or network entitlement.
The first test link failed when two Swift filenames differed only in case. Renaming the fixture fixed it.

The normal build leaves the extension out, because opening the app registers
it (seen on 2026-12-26). Add it to the build again when the app is installed.

At installation, sign the extension with its sandbox entitlements before
signing the enclosing application. Install the complete bundle. Let macOS
discover the embedded extension and enable the preview in System Settings
if needed. A person should press Space on a Markdown copy and confirm which
provider Finder used. I did not register the extension, reset Quick Look,
sign or install the app.

## Reader and editor checks added on December 26

Use the release binary, private TMPDIR and mac-slot from the editor setup.
Set `project="$HOME/.t3/projects/simple-md-blood"` and `bin="$binary"`.
See NUMBERS.md for the PDF reader build and theme comparisons.
Run each window proof through its own call to tools/when-free. The app
uses prohibited policy through finishLaunching and accessory policy before
window creation. A notification stops even a brief activation. Keep the
launcher guard. These runs did not test a launch with T3 Code in front.

```sh
for proof in output typography viewer tables patterns controls review split fold navigation
do
  tools/when-free "app/proof/$proof" "$bin" || exit 1
done
python3 -B app/proof/html_export.py "$bin"
```

* The File menu exports to a new name only. Print uses the same pages.
  Try a real save panel, Cmd-P and a PDF reader that supports tagged text.
* The View menu chooses colors independently of light or dark appearance
  and GitHub typography. The footer has Outline and reading size controls.
* Open two files. Command and backslash show the previous tab on the right.
  Command, Option and Right moves keyboard scrolling between the panes.
  The right pane scrolls independently. app/proof/right checks Copy, Find,
  anchor navigation, web dispatch and relative file links. File links open
  read only in a separate tab. Use BY-HAND.md for the manual checks.
  Editing and Outline return to one pane. Cmd-Shift-J hides the footer.
* In Read, Return opens a loaded picture. Use the arrow keys and Escape.
  In Side by Side, choose View Picture through the command palette.
  Headless rendering accepts `--beside PATH`, `--viewer`, `--colors 0`
  through `--colors 3`, `--reading-size N` and `--github-style`.
* In Source, choose Fold or Unfold with the caret in a heading section.
  A selection or edit expands folds. Try composition and VoiceOver by hand.

## Split, Zen, tables and nearby files

Use the release executable and a private TMPDIR. Run these from blood
through mac-slot. Each command gets its own inactive window guard.

```sh
for proof in right zen long-table nearby drop
do
  tools/when-free "app/proof/$proof" "$bin" || exit 1
done
```

* A local link in the right reader opens in a separate read-only tab.
  Following an anchor stays on the right. The copy proof checks the
  private clipboard. It records a web address without opening it.
* Zen hides the strip containing the standard close button. This relies
  on the AppKit view hierarchy on macOS 27.4. A missing strip or one
  taller than 160 points falls back to hiding just the title and footer.
  Check a real tab group and full screen before shipping.
* Sorting temporarily joins table slices and restores them before edits
  or another sort. Multi-block tables above 512 KiB or an estimated
  8,192 cells remain sliced. The estimate allows 33 rows per slice.
* Open Quickly starts with tabs and recent files. Typing starts a folder
  walk only for a directly opened document. It skips the home directory and its ancestors, the home Library, links, dot entries,
  node_modules and .app folders. It stops at depth six or 20,000 entries
  and shows up to 200 matches. No Git ignore rules or Spotlight results.
* Native app.m has 711 lines, picker.inc has 88, and the shared Metal
  renderer grew by 22. Test code adds 15 lines in walk.inc, 24 in
  resources.inc and 57 in metal_cost.m.
