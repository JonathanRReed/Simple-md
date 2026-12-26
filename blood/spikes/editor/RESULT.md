# Typing in 5 MB of Markdown

**Stock editor: no.** The field takes a single style. Desktop Blood 0.0.23
also leaves multiline typing, hit testing, selection paint and caret placement
to the app. This alone rules it out for SimpleMD's source editor.

**Custom editor on ui: pending native measurements.** The prototype uses a
piece table and an array of line starts. It reads only the logical lines
needed to fill 22 rows. CoreText supplies positions at grapheme boundaries
through `WindowHost.field_offsets`. Rows wrap at spaces, then at graphemes.
The first pair of double asterisks on a line changes both weight and color.
Headings use the same bold face. There is no Markdown parser in the loop.

**Native work.** Keep the document and undo stack in Blood. Bridge the macOS
text client for explicit replacement ranges, surrounding text, point lookup
and long commits. Add accessibility and spelling separately. The 49 lines in
`native/input.m` drive the existing client and read peak memory for this test.
They do not implement those production services.

## Input and correctness

The in-process test attaches the real `UiMetalView` to a headless shell.
It calls `insertText:replacementRange:`, `setMarkedText:selectedRange:replacementRange:`
and `unmarkText`. Each call goes through the host queue, `Window.event_input`,
`Scene.input_with` and the editor's `on_input`. The replacement range is
`NSNotFound`. Arrows, Backspace and undo are local scene events.

The LF and CRLF runs passed. Each of 🦦, 👨‍👩‍👧‍👦 and 🇯🇵 moved as one grapheme,
deleted in one Backspace and returned with one undo. A second undo removed
the insert and redo restored it. The acute mark cancelled without a write,
then committed as é on a second attempt. The Japanese updates were に, にほ,
にほん and 日本 before the final 日本 commit. The test checked the whole
document after each provisional update and each committed change. It queried
`firstRectForCharacterRange:actualRange:` after each mark and compared it to
the rectangle used for the painted caret, in view points. No window was shown.

The VM refused the random edit test at its 64 MiB byte cap. All three tests
passed with the native engine. Across eight seeds the property test made
4,000 UTF-8 splices, checked bytes and line starts against a plain string
after each edit, undid every edit and redid all of them. Focused tests check
word movement, Shift selection, CRLF deletion and redo invalidation.

## Reproduce

From the repository root run

```sh
cd blood/spikes/editor
../../bloodw check
../../bloodw lint
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 2 --limit 135 -- bash run.sh
```

The lock pins Blood packages at f3fc22cb0. The script builds with
`../../bloodw build typing.main --release --opt 3 -o build/typing`. Each
benchmark starts a new process. `measure.py` generates two identical halves
so byte 0 and the exact midpoint both start the same heading. Each block has
prose, emphasis, a table, code, an accent, emoji, Japanese and a 1,410-byte
paragraph on one logical line. Padding makes the files exactly the named
sizes. The 5,000,000-byte file has 46,788 CRLF endings. Smaller benchmarks use LF.
The final newline puts EOF on an empty line.

The viewport is 880 by 600 points. First frame starts before the file read,
window creation and indexing. Process launch and file generation are excluded.
Each typing sample starts at a committed "x" and ends after
`Scene.step_host_with` returns an encoded frame. The second timer includes
`present_offscreen` and, for the custom editor, publishing the IME cursor.
The offscreen Metal path waits for a command buffer. Its fence query returns
zero for completed work, so an unchanged token does not prove a dropped frame.
Neither timer includes physical keyboard latency or display scanout.
Peak memory is process peak RSS before window close, measured by `getrusage`.

Stock routes each commit by hand through `Scene.edit_document`. Its selection
comes from the mounted pane. It scrolls to a fraction of the field height.
That is only an estimate of the location. The custom path sends the commit
through `Scene.input_with`, `v.on_input`, the piece table and a fresh layout.
It checks that every typed character advances the caret and keeps it in view.
Each position gets 100 consecutive insertions. Repositioning happens outside
the samples. Wheel runs use 10 steps down and 10 up, 24 points for stock and
one 25-point row for custom. Above 10 KB the stock script stops that size
after 1.8 seconds at a position and at least five edits. It ends scrolling
early if the first frame and scroll take over two seconds. The process timeout
is 12 seconds per file.

The first queued attempt used the same command with a 180-second limit at
commit 31391c1. It stopped on stock 5 MB at a 2.4 GB job footprint against
the 2 GB limit. That is the queue's group measurement, not peak process RSS.
The retry skips Metal submission for stock 5 MB only. Its timings still
include host measurement, layout and GPU encoding. We cannot claim that a
stock 5 MB file reached the display.

## Desktop behavior and missing work

These estimates are engineering days for one macOS developer, including
focused tests. They exclude cross-platform work and a full product review.

| Behavior | Stock | Custom prototype | Work remaining |
| --- | --- | --- | --- |
| VoiceOver | Field name and value. No automatic multiline selected range | Visible labels only. No editable document or caret | 5 to 10 days for an AX text area, UTF-16 range queries, bounds, actions, notifications and VoiceOver testing |
| System spelling | No binding | No binding | 3 to 5 days for NSSpellChecker, revision checks, underlines and corrections |
| Double-click | No multiline word hit test | Click count plus `ui.edit_run` | 1 to 2 days to test punctuation and replace simple word rules for CJK |
| Shift-click | No multiline extension | Handles `e.mods.shift` | 1 day to verify real modifier delivery and anchor behavior |
| Drag selection | No multiline drag | Extends inside the viewport. No timed edge scroll | 2 to 3 days for a timer, wrapped row traversal and cancellation |
| Option and Command arrows | Single-line helpers only | Left and right move by word or logical line. Shift extends | 2 to 4 days for visual line ends, vertical movement, paragraph and document jumps |

Source basis in Blood's `pkg/ui` tree: `editor.blood` declares one field,
`view.blood` stores the entire value, and `doc/doc.blood` copies both sides
of a splice except at EOF. `slab/field.blood` skips multiline fields in
`refresh_field_chrome_with`, `place_field_hit` and `focused_single_field`.
`a11y.blood` supplies a field value. `mac/a11y_mac.m` asks the focused text
client for its selection. `text/edit_core.blood` supplies the key and word
rules. This is source evidence for accessibility and shortcuts. No assistive
technology was activated.

## Limits and manual checks

The biggest open risk is losing text during live IME replacement. The shell
ignores explicit replacement ranges, exposes only marked text to substring
requests, and limits a commit to 1,023 UTF-8 bytes with 16 pending slots.
The prototype displays preedit at a collapsed caret. It does not handle
reconversion of an existing selection, clauses, bidirectional hit testing,
mixed line ending policy for Enter or an offscreen composition.

On a disposable copy, try Character Viewer, Option-E then E, Escape during
composition, Japanese candidate paging and reconversion over selected text.
Check the candidate panel after scrolling, moving displays and changing scale.
Exercise focus loss, key repeat, drag beyond each edge, VoiceOver range reading
and spelling corrections. Compare saved bytes against the expected UTF-8.
A detached text client cannot verify any system panel or screen coordinate,
the physical key sequence, keyboard layout, responder chain, or save path.

The line index shifts every later offset on insert. Piece lookup scans flat
spans. Sequential typing coalesces into one added span, so fragmented editing
needs a separate run. Seeking rescans a UTF-8 prefix for the UTF-16 position.
Scrolling upward across a wrapped line jumps to its start. One very long line
still needs a complete shape and hits the host's 1 MiB field-offset limit.
The spike has fixed dimensions, unbounded history and no production file I/O.
