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

## Writing commands on the December 26 checkout

The comparison uses c881a4e and the writing changes in
`t3/blood-writing-tables-find-and-paste-as`. Run these commands in the
Mac queue from the Blood directory. The first takes an absolute path
to the release executable.

```sh
python3 -B app/proof/writing.py "$bin"
python3 -B app/proof/editor_measure.py writing
python3 -B app/proof/editor_measure.py kills 1000 613800
```

The timing run inserts 100 letters at each of the start, middle and end
of a generated note in Source. The table gives milliseconds. Each run
contributes its highest p95 among the three positions. Work subtracts the
explicit Metal wait for each letter. Finished includes the wait through
the offscreen fence. Neither measures the display.

| Note | Work before | Work after | Finished before | Finished after |
| --- | ---: | ---: | ---: | ---: |
| 10,000 bytes | 0.667 | 0.627 | 5.767 | 6.103 |
| 10,485,760 bytes | 0.662 | 0.663 | 5.988 | 5.967 |

These are medians over three runs per build in the same queue slot.
The order was before, after, after, before, before, after. The one minute
load average ranged from 12.62 to 13.36 on 14 cores. Both builds missed
the 2 ms finished frame target. The results do not establish a speedup.

The first separate runs gave 0.626 and 0.660 ms of work before the
changes at loads 8.69 and 8.39. They gave 0.945 and 0.938 ms after at
load 13.06. The load difference prompted the paired comparison.

The interruption run passed 1,000 kills and 15,774 acknowledgements
at starting load 14.62. The window suite passed all 26 names with
Metal and CPU. The first slot skipped the windows because T3 Code had
focus. The Metal export proof needed the read_pdf helper built before
it could check the exported document. See NUMBERS.md for that command.

The final mixed run passed 200,000 steps, including 12,386 marked text
commits, at starting load 12.37. Each process verified 50,000 steps.

```sh
python3 -B app/proof/editor_measure.py mixed 50000 511310 511315 511321 511326
app/alone test -k page. -k markdown. -k app. -k links -k config -k copying -k mdx --engine native --release --timeout 120
pkg/session/alone test -k session. --engine native --release --timeout 120
```

The app selection passed 153 tests. Session passed 24. Both reported
zero failures and zero refusals. The separate focused selection included
the clipboard HTML and Live cell tests by title and passed 63 tests.

## Second writing pass

I saved the first writing pass locally before editing. Both builds use
the same probe. The old draw timer was attached to the picture viewer.
The corrected timer runs before the editor submits its frame. A timer
in the temporary session copy separates Markdown token updates from edits.

I ran `python3 -B app/proof/editor_measure.py writing` with the two
instrumented release builds in one Mac queue slot. The order was before,
after, after, before, before, after. Load ranged from 6.28 to 6.42 on
14 cores. The input was generated ASCII prose with 1,000 byte paragraphs.
Each position received 100 letters. The entries are medians of three
runs in milliseconds, taking the largest p95 at the start, middle or end
for each metric. The percentiles are independent and cannot be added.

| Stage | 10 KB before | 10 KB after | 10 MiB before | 10 MiB after |
| --- | ---: | ---: | ---: | ---: |
| Text client | 0.0055 | 0.0044 | 0.0052 | 0.0059 |
| Edit and input handling | 0.0266 | 0.0247 | 0.0282 | 0.0325 |
| Incremental Markdown | 0.0139 | 0.0105 | 0.0191 | 0.0191 |
| Layout | 0.1349 | 0.1168 | 0.1433 | 0.1417 |
| Caret positions | 0.2717 | 0.0042 | 0.2578 | 0.0056 |
| Draw commands | 0.0121 | 0.0337 | 0.0112 | 0.0509 |
| Submission excluding GPU wait | 0.2754 | 0.1648 | 0.2529 | 0.2938 |
| Offscreen GPU wait | 3.8405 | 3.0727 | 3.6824 | 5.6022 |
| App work | 0.6796 | 0.3244 | 0.6430 | 0.5425 |
| Finished frame | 5.0803 | 3.4128 | 4.8373 | 5.9113 |

Replacing vector writes alone did not help. Asking CoreText for even the
last stop on each changed line accounted for most of the caret cost.
Printable ASCII in a fixed width paragraph now uses the font advance.
Other paragraphs keep CoreText positions. After each timed series the
probe checks every visible stop against CoreText to 0.01 point.

Both sizes missed the 2 ms finished frame target. The 10 MiB GPU wait
rose despite less app work. The probe measures an offscreen fence.
It cannot measure display latency or prove performance for other scripts.

The mixed run on seeds 631421, 631422, 631429 and 631436 passed 200,000
steps at starting load 9.89. The interrupt run at offset 820031 passed
1,000 kills and 15,526 acknowledgements at load 9.56. The later change
to the clickable part of a disclosure was checked separately in
`app/proof/writing.py`. The mixed and interruption runs do not click
disclosures.

Run `tools/proofs "$bin" large_find.py` once per renderer in the queue.
The test canceled two literal queries after visible hits appeared,
searched the 10 MiB file again and replaced two regular expression
matches with captures. It compared the saved file with the expected
bytes. The largest measured main thread search or replacement step
was 2.647 ms on Metal at load 6.85 and 1.527 ms on CPU at load 16.20.
This times query setup, slices and the edit command. It excludes frame
presentation and does not establish a 4 ms bound for dense Replace All,
other patterns or other machine loads.

The final release selection passed 153 tests, and the session selection
passed 24. Both reported zero failures and zero refusals. The 26 default
window proofs and four additions passed with both Metal and CPU.
The additional proofs were `large_find.py`, `corrections`, `side-editor`
and `vim-window`. The correction test supplies its own replacement.
It verifies that a fenced code example stays unchanged and that one undo
restores the original spelling. Actual dictionary results, smart quotes
and custom replacements still need a person.

## Writing regression pass

The initial byte probe failed 23 cases, including the two disputed table
expectations described in EDITOR.md. The edge probe passed before edits.
The window reproduced the Find fault with both typing and an input method
commit. A separate probe confirmed the corrupted result, `Y barX`. The
Vim Normal mode probe reproduced an unwanted Japanese commit.

The final transaction run used `transactions.py 882771 300000` after its
private build. Of 300,000 commands, 216,494 changed the document. Every
command kind made edits. All edits matched the declared byte ranges and
restored the text, primary selection and extra cursors through undo and
redo. The test bypasses journal output in its copy. It cannot tell whether
an otherwise valid declared range was the one the writer intended.

The initial 236 Vim comparisons found 51 differences. After repairs the
original batch form had one difference. A downward motion on the last
line stopped the rest of Vim's batch, including a later paste. Running the
paste as a separate command matched the editor. All 236 checks with that
distinction passed. Three seeds covering 7,700 generated sequences also
matched the text, caret and two registers. The generated cases include
multibyte text and exclude joined emoji. They sample supported commands,
not every Vim key.

The original Live Preview proofs passed even without the image hit
handler. The new test clicked inside the image and failed at the expected
source offset when that handler was removed. A separate omission build
disabled one behavior at a time. Each focused check passed with the
behavior enabled and failed when disabled.

| Area | Omissions caught |
| --- | --- |
| Writing | Cell navigation, row editing, mixed styles, second toggle, multiple cursors, restored cursors, list renumbering, URL paste, plain paste, table paste, completion, divider, Vim dispatch, folding, formatting and task changes |
| Page | Inline caret anchoring and table caret mapping |
| Window | Whole words, selection scope, capture groups, early visible matches and private spelling correction |

These checks cover behavior groups. They do not prove every individual
line is necessary. The delayed search and correction builds also passed
the supplied race cases. Native input tests use the inactive window and
a private board. Physical keyboard and candidate window behavior still
need manual testing.

### Regression timings

I compared three release binaries in the Mac queue using
`app/proof/editor_measure.py writing`. The control used the second
writing pass with only the caret-position loop restored from c881a4e.
The other two were the second pass as received and the repaired editor.
The first attempt at staging the control included an unrelated benchmark
package missing from the app lock. I then copied only the files present
in the app mirror. I ran each order of the three binaries once. The
second experiment reused the binaries for 12 rounds at 10 MiB with
rotating order. Load ranged from 7.66 to 8.92 in the first experiment
and 6.98 to 8.81 in the second.

The entries are milliseconds. Each run contributed the largest p95
of 100 inserted letters at the start, middle and end of the note. Each
cell gives the median of those values. Work excludes the GPU fence wait.

| Note and runs | Metric | Old caret loop | Second pass | Repaired editor |
| --- | --- | ---: | ---: | ---: |
| 10 KB, six | Work | 0.506 | 0.293 | 0.283 |
| 10 KB, six | Finished | 2.846 | 2.543 | 2.440 |
| 10 MiB, six | Work | 0.488 | 0.345 | 0.306 |
| 10 MiB, six | GPU wait | 2.078 | 3.125 | 2.394 |
| 10 MiB, six | Finished | 2.613 | 3.550 | 2.722 |
| 10 MiB, twelve | Work | 0.961 | 0.472 | 0.512 |
| 10 MiB, twelve | GPU wait | 4.335 | 4.009 | 3.109 |
| 10 MiB, twelve | Finished | 4.817 | 4.289 | 3.539 |

At 10 MiB the old loop finished sooner than the second pass in four of
six pairs, then one of twelve. The repaired build ranged from 3.039 to
15.544 ms in the repeat, with GPU waits between 2.800 and 12.903 ms.
I found no consistent finished-frame regression attributable to the
caret change. I kept the fixed-width calculation. The 2 ms target is
still open. These timings cannot establish the instant of display.

The final editor passed 155 selected app and package tests and 24
session tests without failures or refusals. All 31 window checks passed
in each renderer. The 10 MiB search and replacement proof measured
0.710 ms on Metal and 0.700 ms on CPU for its longest timed step.
The mixed run with seeds 930272 through 930275 passed 200,000 steps,
including 12,557 marked commits, at starting load 6.57. The kill run at
offset 950550 passed 1,000 interruptions with 15,634 acknowledgements
at starting load 7.04. Page lint still advises renaming Theme.make.
