# Mac input on pkg/text

The full-window editor opts into `ui.MacClient` on the main thread. It
exposes one AXTextArea for the page and hides the painted labels. Stock
fields still use the original bounded UI event path. The menus spike and
its monitor are unchanged.

AppKit gets a mutable UTF-16 copy at attach. Blood sends changed ranges
after that. This costs a second copy and a prefix edit can move the suffix.
It lets an IME read its previous edit before the frame. Blood owns the mark,
the selection, the clauses and a growable FIFO. Drain it before an external
edit. Never hold the client box across a call that can dispatch AppKit input.

An implicit commit replaces the mark or selection. An explicit edit inside
a mark preserves both ends. An edit outside finishes the old mark first.
Escape and unmark cancel in this spike. Losing focus commits the mark.
External edits move the mark and the selection to restore on cancel through
`text.Delta`. An overlapping external edit fails before the document changes.
After an external edit the client refuses explicit replacements until a
fresh substring read. AppKit supplies no revision token for a later request.
Command-Shift-V inserts the next refused string at the chosen point.
Recovery lasts only until the window closes.

## Evidence

Run in `blood` with the pinned compiler. The runner stages local ui and text
in a disposable workspace under `spikes/input/build`.

```sh
./bloodw pkg lock
./bloodw check pkg/ui/
tools/light ./bloodw test pkg/ui/mac_smoke_tests.blood -k 'Mac hosts compile' -k 'the headless Mac host' --engine native
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 2 --limit 70 -- bash spikes/input/run.sh prove
```

Both native smoke tests passed. The VM refused host effects. An earlier
standalone link failed because it needed the editor symbol. Attaching the
callback with the view fixed it.

The in-process probe calls a real headless UiMetalView. No system events,
screen capture, user pasteboard or accessibility permission are involved.

* LF and CRLF passed grapheme movement, deletion, undo and redo for 🦦,
  👨‍👩‍👧‍👦 and 🇯🇵, acute cancel and commit, four Japanese updates and final
  commit. The probe compares the document and painted caret.
* Explicit word correction, reconversion, two underline runs, partial edits
  inside the mark, an outside replacement, crossing a line break and emoji,
  and the focus-loss handler passed. A split surrogate and a stale edit
  left their strings in recovery. The external insertion moved the mark.
* The editor checked 1,000 numbered commits before one drain and all bytes
  of one 5,000,000-byte commit. A second 5 MB went through the paste entry
  after clipboard decoding. The frame drew 22 rows after skipping 100 wraps.
* Seed 748129 drove 100,000 operations against flat UTF-16 arrays. Every
  step compared the committed document, provisional text, selection and
  mark. Zero mismatches. A shorter development run caught cancellation
  restoring the wrong selection after an external edit.
* AX value, character count, selection read and write, line, line range,
  substring, visible range, bounds and point lookup agreed with the sample
  text and layout. A wrapped range returned the first row to the IME and
  the union to AX. Synthetic host events exercised button, modifier and
  click-count decoding through on_input.

## Timing

One queued run per revision on an Apple M4 Pro, macOS 27.4 build 26D5036g.
The first spike's generator produced 5,000,000 bytes with CRLF. Each cell
uses 100 consecutive x insertions at one position, nearest-rank p95 in ms.
The timer starts before insertText, includes the Blood queue, document
edit, layout and geometry publication, and stops on return from
Scene.step_host_with. It excludes Metal presentation, hardware and scanout.
The first spike started at a scene commit and skipped the Mac client.

| Run | Start | Middle | End | Load before samples |
| --- | ---: | ---: | ---: | --- |
| First editor spike, 5d53852 | 0.794 | 0.740 | 0.060 | 12.38 / 16.34 / 21.33 |
| a8cbb46, before paste shared the queue | 1.098 | 1.044 | 0.095 | 9.30 / 10.87 / 12.82 |
| ca2f304, final client | 0.981 | 0.859 | 0.071 | 7.41 / 9.99 / 12.35 |

## Limits and manual checks

Against 9f575a0 the host Objective-C diff is +245/-13 including the two
includes. The Mac Blood client adds 279 lines. The native probe adds 68.
The editor uses a fixed viewport. Geometry covers the published rows and
AX line numbers count logical lines. It scans line ranges on demand. Giant
lines start a new visual row every 4,096 UTF-16 units, adjusted for scalar
and CRLF boundaries. Bidirectional layout, automatic edge scrolling, a
persistent recovery UI and saving are outside this spike.

After the build, run `spikes/input/build/typing live` from `blood`.

1. Try Option-E then E, the accent popup, dictation, autocorrect and paste.
   Select Japanese text, reconvert, page candidates, cancel and switch apps.
2. Check the candidate panel on a wrapped line, after scrolling and on a
   second display. Try right, Control and middle clicks and click counts
   with an event breakpoint. This spike has no popup menu.
3. Use VoiceOver to read by line, change the selection and type. Check
   focus, selection and value announcements against the painted text.
