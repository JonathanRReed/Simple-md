# Editor measurements

The final timing run used 35e8408 on an Apple M4 Pro. The tests use generated files in the project and headless release builds with CoreText and offscreen Metal. No result measures hardware input, the foreground compositor or display scanout.

From `blood/`, run `mkdir -p build/tmp` and `export TMPDIR="$PWD/build/tmp/"`. Use `~/.local/bin/mac-slot run --project Simple-md-Blood --gb 5 --limit 295 -- python3 -B app/proof/editor_measure.py`. The driver builds in the same locked `build/instrument` folder on every invocation. The input repeats 998 ASCII bytes and two line breaks. Load was 3.56, 3.38, 3.43 for 5 MB and 4.09, 3.50, 3.47 for 50 MB.

## Source input

Each cell gives p95 milliseconds for 100 consecutive single-letter insertions. The timer starts before the Mac client's paste entry and ends after the offscreen fence. Work includes input, Markdown, layout and presentation, with only the explicit Metal completion wait subtracted from each individual sample. Finished includes that wait. The driver calculates the two percentiles separately. The aged cases first applied 100,000 scattered insertions to the session and page, then refreshed the client mirror once. They did not draw 100,000 frames.

| File | Work start | Middle | End | Finished start | Middle | End |
|---|---:|---:|---:|---:|---:|---:|
| 5 MB fresh | 0.420 | 0.238 | 0.070 | 2.111 | 1.908 | 1.445 |
| 5 MB aged | 0.410 | 0.341 | 0.099 | 1.172 | 1.051 | 0.542 |
| 50 MB fresh | 0.399 | 0.250 | 0.089 | 2.098 | 1.904 | 1.488 |
| 50 MB aged | 0.470 | 0.357 | 0.134 | 2.201 | 2.021 | 1.563 |

All 12 work cases met 2 ms. Four finished cases exceeded 2 ms. In the first profile on ff62847, inserting at the start of 50 MB cost 1.160 ms in the UTF-16 mirror, 0.516 ms in caret geometry and 2.084 ms in presentation at p95. The finished p95 was 3.861 ms. Load was 3.02, 3.12, 3.39. The mirror now keeps a gap at the insertion point. Uniform printable ASCII rows reuse the measured advance when the full line extent agrees. In the final run the same mirror and geometry measurements were 0.004 and 0.237 ms. The GPU wait alone took 1.691 ms. These are separate distributions under different loads.

- Read and Source alternated 20 times per file. Switching took 1.465 ms p95 for 5 MB and 1.720 ms for 50 MB. Both met 8 ms.
- A single 1 MB paste at the start of each aged file took 4.196 and 6.452 ms through completion.
- One literal replacement of 50,000 matches in 950,000 bytes took 7.369 ms for planning and applying the session edit. The first profile took 43.360 ms. Dense matches now use one bounded replacement while preserving separators. This excludes the client mirror, frame and regex search.
- With 5 MB open the process used 200.45 MiB after 4.52 seconds, then 86.16 MiB after another 6.01 seconds. Graphics accounted for 20.31 MiB at the end. CPU time rose by 11.797 ms in the first interval and 1.756 ms in the second, about 0.26% and 0.029% of one core. Blinking stops after about five seconds. This is one process sample.
- Add `many` to the command above. One run at load 3.16, 3.30, 3.40 used 12 threads with one note and 12 with 20. The generated notes began with a single numbered line. Immediately after editing, physical footprint grew from 233.41 to 697.53 MiB. The graphics portion grew from 218.84 to 586.80 MiB. These are 20 headless window renderers. A second run after b6df28f at load 3.72, 4.20, 3.92 repeated the 12-thread measurements. After 10.17 seconds at rest, 20 windows used 499.58 MiB with 388.48 MiB in graphics and 13 process threads. The graphics cost is still high.

## Live Preview

Add `calm` to the timing command. The final run on the change in b6df28f at load 3.66, 4.33, 3.95 compared reader baselines with Live Preview at each valid source stop. It excludes replaced rows, checks that the other text runs remain present, and scrolls to the caret before comparing. It recorded no missing focus.

| Proof document | Stops | Above, pt | Below, pt |
|---|---:|---:|---:|
| live.md | 467 | 0 | 0 |
| first.md | 10,284 | 0 | 0 |
| second.md | 2,007 | 0 | 0 |
| complex.md | 628 | 0 | 0 |

There were no moved lines below to list. This check does not measure movement inside a replaced row, horizontal panning through a long URL, changes while typing, or the bounds of non-text drawings.

Use `python3 -B app/proof/live.py BINARY --reference` through mac-slot. The PNGs in `pictures/live/` use `--headless-render --caret BYTE`. I reviewed the original seven, then the long target, nested quote, wrapped table, HTML and footnote pictures. The second pass fixed a return arrow collision and used both lines of a wrapped row. The comparison has the shared 0.5.0 Read renderer on the left and Blood Live Preview on the right. The old driver cannot display an editor caret. Use `--headless-render app/proof/live.md OUT --side --width 1160 --height 810` for the split picture.

## Mixed sessions and recovery

Use `mixed 50000` after the measurement script. It launches four isolated processes in parallel with seeds 17, 51, 227 and 1229. Each owns three files. Each step compares the affected document with a plain model, including client text, fresh Markdown tokens, source wrap geometry, selection and caret visibility. In Live it also compares a fresh reader layout and focus. The panes switch by document ID. Native tab activation is a separate window check. Every final file must match the model byte for byte.

At 35e8408 one run took 70.09 seconds excluding compilation, starting load 4.22, 3.55, 3.49. All 200,000 steps passed, including 12,462 marked commits, 324 outside updates and 168 close and reopen cycles. Each process injected full-disk errors on log writes five and six and file writes one and two. The app used real files for the other operations. The injected errors do not model an actual stalled volume. The timed run includes ordinary input, paste, heading commands, undo, redo, scrolling, mode changes and saves. Its randomized documents are deliberately short.

Use `kills 1000` for the interruption run. The supervisor chooses a random acknowledgement and delay, kills the headless process and starts the same executable to recover. It checks each document against its last acknowledged state or the one later edit proposed before the kill. A closed and retired log falls back to the saved file. Counts are acknowledgements of document state, including steps without a text change. These results do not prove recovery of input still in memory or survival of a power loss.

The final interruption run on 35e8408 completed all 1,000 kills in 154.85 seconds at starting load 6.07, 4.09, 3.69. It observed 18,379 acknowledged states. The combined queue job ran the mixed and kill scripts in sequence with 5 GB and a 325 second limit. Both built in the fixed folder. The earlier guard decision used the same two tests on dc313bb with 200,000 steps in 69.99 seconds and 1,000 kills in 154.91 seconds. The later run includes the new Mac mirror, search, image, side view and performance code. The random selection of operations does not exercise every menu command.

The Mac input spike, `bash spikes/input/run.sh prove` under mac-slot with 3 GB, passed 100,000 UTF-16 operations, composition, accessibility queries and volume checks. A separate native buffer test compared 100,000 UTF-16 edits with NSMutableString. It includes insertions larger than the free space in the gap. The spike and the window test do not establish hardware dictation, accent popovers, a real third-party input method or spoken VoiceOver output.

## Twenty documents with one renderer

The `app/proof/start` command in NUMBERS.md ends with the same
`editor_measure.py many` job as above. One run started at load 7.53, 7.74,
6.44. Immediately after editing, the single document used 228.83 MiB and
the twenty documents used 235.09 MiB. After 10.13 seconds at rest the
twenty documents used 25.08 MiB, including 4.41 MiB of graphics. The prior
run used 499.58 MiB, including 388.48 MiB of graphics. Both measurements
use offscreen renderers. Neither includes twenty native window objects.
All twenty files matched their expected bytes and three drafts reopened.

The shared renderer keeps its glyph and icon atlases. Each frame releases
its vertex and staging buffers after submission. A Metal command retains
the resources it needs through completion. The inactive window driver also
checks which tabs stop drawing. Actual occlusion and the absence of a flash
on return need a person.

## Safety reruns on the shared renderer

From `blood/`, with `TMPDIR` set as above, I ran both commands in one
mac-slot job with 5 GB and a 375 second limit.

```sh
python3 -B app/proof/editor_measure.py mixed 50000
python3 -B app/proof/editor_measure.py kills 1000
```

On the final source the four seeds passed 200,000 steps in 90.37 seconds
at load 7.23, 7.52, 6.44. The 1,000 interruptions passed with 18,332
acknowledgements in 163.00 seconds at load 8.89, 8.03, 6.77. The editor,
actions, open policy and real file proofs passed in a separate job. All 120
copies matched their expected bytes, permissions and tags.

An earlier run stopped at interruption 623 on the five-second save deadline.
I found that an earlier watcher change suppressed editor file notifications.
I restored the editor's notification timing and kept the reader's throttle
separate. I did not establish the cause of that timeout. Two full interruption
runs then passed. No test deadline or recovery assertion changed.

## Reader commands and Source folding

I ran the unchanged safety proofs on b3626be on the M4 Pro. The first
mac-slot job used 4 GB and 280 seconds, starting at load 6.14, 6.20,
6.71. The window, editor, actions, picker, writer and open policy proofs
each ran once through tools/when-free. The writer made 4,906 changes
in its burst at load 6.57, 6.28, 6.74. The reader showed the last 2,508
bytes at the bottom. The real file proof passed all 120 copies with no
extra files. It checked bytes, permissions and tags.

The second job used 5 GB and 375 seconds. Each test ran once in order.
The mixed run started at load 7.68, 6.61, 6.83 and took 101.05 seconds.
Seeds 17, 51, 227 and 1229 each verified 50,000 operations. The kill
proof started at load 9.09, 7.48, 7.14 and passed 1,000 interruptions
with 18,349 acknowledgements in 173.31 seconds. No safety proof failed
or timed out in this worktree. These tests use disposable files.

```sh
for proof in window editor actions picker
do
  tools/when-free "app/proof/$proof" "$bin" "$PWD/build/$proof" || exit 1
done
tools/when-free python3 -B app/proof/writer.py "$bin"
tools/when-free python3 -B app/proof/open_policy.py
python3 -B app/proof/real.py "$bin" "$project"
python3 -B app/proof/editor_measure.py mixed 50000
python3 -B app/proof/editor_measure.py kills 1000
```

The new controls proof initially looked for a checkbox label in a dump
that prints the numeric value first. It now checks both numeric states
and the page's pressed state. The unchecked and checked buttons appeared
together. The separate navigation proof used a supplied result for the
line prompt and a private pasteboard.

## Reader changes and safety checks

On the M4 Pro, I ran the window proofs through mac-slot with 4 GB,
a 280 second limit and a private TMPDIR, using the release binary from NEXT.md.
The final window pass on b4300f6 started at load 4.66, 7.21, 7.30.
I ran each of the following once, in order.

```sh
clang -fobjc-arc -Wall -Wextra -Werror -framework Foundation -framework PDFKit -framework CoreGraphics app/proof/read_pdf.m -o build/read_pdf
for proof in right zen long-table nearby drop window editor actions picker output viewer tables fold split review patterns controls navigation
do
    tools/when-free "app/proof/$proof" "$bin" "$PWD/build/$proof" || exit 1
done
tools/when-free python3 -B app/proof/writer.py "$bin"
tools/when-free python3 -B app/proof/open_policy.py
python3 -B app/proof/real.py "$bin" "$project"
```

All passed. The writer issued 1,284 changes at load 9.27, 8.10, 7.62.
The reader ended at the bottom of the 2,442 byte file. All 120 real-file
copies matched. The open-policy check refused editing after a link and
allowed it after an explicit open. The earlier run after the split change
also passed. Its first attempt stopped at output because I omitted the
read_pdf build. I built the helper and repeated the suite. The private
drop board logged sandbox_extension_consume warnings in window and drop.
The files and expected refusals matched. No safety assertion timed out.

During development the new command check left both tabs open after
Command+W. The shell menu had no explicit target in the inactive window.
It now calls performClose on the current window. The long table first had
no sortable header. After the layout fix a nearest-word click still hit
the neighboring name column. I changed the new proof to locate the
second header by its sort action. The 150-row clipboard and the separate
250-row page test passed. The nearby proof first tried to verify visible
text in an empty file. I put a word in the fixture and reran it.

The mixed and interruption commands are unchanged from the preceding
section. The first run at 168d15d used load 5.87, 6.63, 6.66 for the
four seeds and 8.46, 7.05, 6.80 for interruptions. All 200,000 operations
passed in 90.96 seconds. All 1,000 interruptions passed in 172.44 seconds
with 18,346 acknowledgements.

At 25f34da I repeated both in one 5 GB, 405 second queue slot. The
change after the window run nested a test driver condition for lint and
let the startup probe take 20 samples. No application behavior changed.
The mixed run at load 8.04, 8.03, 7.64 took 94.72 seconds. Seeds 17, 51,
227 and 1229 each verified 50,000 operations. The 1,000 interruptions
at load 11.14, 9.51, 8.28 took 174.13 seconds. All 18,342 acknowledged
states met the recovery check. No interruption test failed or timed out.

## Settings, links, MDX and the hidden layer

The last product change in this checkout was caa6ea0. On the M4 Pro,
the release executable passed each of the following through mac-slot,
with private TMPDIR and the profile and document copies made by each
script. Starting load was 10.86, 14.91, 13.50. Each proof ran once on
that version. No safety assertion failed.

```sh
for name in window editor actions picker output viewer tables fold split right zen nearby drop long-table review patterns controls navigation typography links mdx nearby-roots outline-zen
do
  tools/when-free "app/proof/$name" "$bin" || exit 1
done
tools/when-free python3 -B app/proof/settings.py "$bin"
tools/when-free python3 -B app/proof/writer.py "$bin"
python3 -B app/proof/real.py "$bin" "$project"
tools/when-free python3 -B app/proof/open_policy.py
python3 -B app/proof/mdx_output.py "$bin"
app/proof/run "$bin" "$PWD/build/tmp"
python3 -B app/proof/hostile.py "$bin"
```

All 120 real file copies matched. The headless drive matched 13 lines.
The seven hostile inputs passed at load 8.57, 12.85, 12.89 without
a loopback request. The activated window guard and the test clipboard
remain in use. The measurements cover no physical keyboard or display.

I ran `python3 -B app/proof/editor_measure.py mixed 50000` once through
mac-slot at load 10.60, 14.50, 13.40. Seeds 17, 51, 227 and 1229 each
verified 50,000 steps. I ran the same command with `kills 1000` at
load 9.83, 12.97, 12.93. All 1,000 restarts recovered an allowed version
across 18,326 acknowledged states. The commands ran in sequence in
the same build directory. They took 93.76 and 190.86 seconds.

On earlier runs, output stopped because build/read_pdf was missing.
I compiled app/proof/read_pdf.m as in NUMBERS.md. The editor guard
stopped on active 1 and its next attempt waited out a 50 second
foreground limit without starting. Both proofs passed on guarded reruns.
One overlapping build superseded a named test selection after 117 passes.
The final isolated release selection ran 123 tests with zero refusals.

```sh
app/alone test --engine native --release -k 'markdown.' -k 'page.' -k 'diagram.' -k 'app.config' -k 'app.links' -k 'store.three-way-merge' -k 'store.save keeps mixed' -k 'session.spelling checks'
```

The app, markdown, page, diagram, session and store passed check and
lint in their documented mirrors. Page lint still advises renaming the
existing Theme.make constructor. See BLOOD-PROBLEMS.md for the service
wiring diagnostic when checking session in the app mirror.
