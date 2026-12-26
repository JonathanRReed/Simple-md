# Typing in 5 MB of Markdown

**Stock editor: no.** The field takes a single style. Desktop Blood 0.0.23
also leaves multiline typing, hit testing, selection paint and caret placement
to the app. This alone rules it out for SimpleMD's source editor.

**Custom editor on ui: yes for a prototype.** On the 5 MB file, the worst
typing p95 across three positions was 0.794 ms to encoding and 1.991 ms
through offscreen presentation. Stock took 50.463 ms p95 at the start
before Metal submission. Keep the custom drawing path and qualify live text
input before building the daily editor. The prototype uses a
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

## Queued measurements

Apple M4 Pro, 14 logical cores, 24 GiB, macOS 27.4 build 26D5036g.
One complete queued pass of commit 5d53852. Load averages were
12.38 / 16.34 / 21.33 before each custom file and stock 10 KB,
then 12.19 / 16.24 / 21.27 for the remaining stock files. The earlier
aborted pass is excluded. Its one-minute load was 22.29 before stock 5 MB.

All times are milliseconds. Each triple is p50 / p95 / max, nearest rank.
Each typing cell has 100 samples unless a smaller count follows the triple.
A blank cell means the size stopped early. EOF shows the last short line and
the new line only. It has less text to draw than the other two positions.

| Input to encoded frame | Start | Middle | End |
| --- | --- | --- | --- |
| own 10 KB | 0.587/0.683/0.714 | 0.601/0.683/0.849 | 0.037/0.056/0.095 |
| own 250 KB | 0.591/0.711/0.804 | 0.558/0.645/0.708 | 0.037/0.060/0.100 |
| own 1 MB | 0.565/0.630/0.690 | 0.568/0.643/0.803 | 0.036/0.048/0.069 |
| own 5 MB | 0.623/0.794/0.922 | 0.622/0.740/0.775 | 0.043/0.060/0.099 |
| stock 10 KB | 6.065/6.358/6.474 | 6.103/6.400/6.466 | 6.140/6.409/7.381 |
| stock 250 KB | 8.742/9.273/9.757 n=63 |  |  |
| stock 1 MB | 31.481/32.327/32.327 n=17 |  |  |
| stock 5 MB | 48.413/50.463/50.839 n=38 |  |  |

First frame is one observation per process. Scroll has 20 samples per row.
The last column gives typing p95 including offscreen presentation at each
completed or partially measured position, in start, middle, end order.

| File | First encoded | First offscreen | Scroll to encode | Scroll through offscreen | Peak RSS MiB | Typing through offscreen p95 |
| --- | ---: | ---: | --- | --- | ---: | --- |
| own 10 KB | 18.722 | 35.303 | 0.449/0.717/0.855 | 1.114/2.420/3.623 | 32.4 | 1.813 / 1.891 / 0.849 |
| own 250 KB | 19.459 | 36.127 | 0.459/0.676/0.835 | 0.984/1.479/1.772 | 32.8 | 2.102 / 1.534 / 0.599 |
| own 1 MB | 19.956 | 35.795 | 0.514/0.742/2.234 | 1.030/1.877/3.151 | 34.8 | 1.809 / 1.780 / 0.948 |
| own 5 MB | 22.859 | 39.398 | 0.497/0.750/0.924 | 0.986/1.650/1.713 | 44.8 | 1.732 / 1.991 / 0.687 |
| stock 10 KB | 22.187 | 46.364 | 0.027/0.041/0.052 | 0.610/0.766/0.884 | 117.0 | 10.346 / 10.246 / 10.525 |
| stock 250 KB | 28.395 | 68.340 | 0.559/0.583/0.593 | 5.355/7.340/8.777 | 817.6 | 29.931 |
| stock 1 MB | 49.075 | 146.643 | 2.137/2.194/2.194 | 18.375/29.205/29.844 | 1216.7 | 116.015 |
| stock 5 MB | 69.499 | skipped | 10.314/10.605/10.734 | skipped | 66.8 | skipped |

The stock 5 MB RSS covers encoding only. The full run exceeded the queue's
memory allowance. Stock 250 KB stopped because the offscreen pass exceeded
the time budget even though encoding alone stayed below 16 ms p95.

[Headless picture at byte 2,500,000](pictures/middle.png)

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
the rectangle used for the painted caret, in view points. On CRLF, the four Japanese updates returned x positions 130.08, 145.26,
160.45 and 146.64 at y 76.00 with a 1.50 by 21.00 point caret. The final
LF and CRLF buffers were 10,045 and 10,047 bytes. No window was shown.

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
