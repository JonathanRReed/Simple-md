# Scoreboard: the best Markdown editor, by measurement

Jonathan's goal (2026-12-26): "use Blood to make the single best MD editor ever made in every measurable metric."

A row is **won** only when the same test, on the same Mac and the same files, has run for us and for every rival that can do the job, and we are ahead or tied at a perfect score. Until then it is open. We never claim a win from a published number, a prototype or a guess. A row we lose stays here, with the reason.

Rivals: SimpleMD 0.5.0 (Electron) first, because it is the app we replace. Then the strongest in each field: native Markdown apps, live-preview apps, and fast general editors. First list: iA Writer, Typora, Obsidian, Bear, MarkEdit, BBEdit, Sublime Text, Zed and VS Code. Versions get fixed before the first comparison. Nothing is installed on Jonathan's Mac for this without asking.

Why each target is where it is: [LIMITS.md](LIMITS.md). The targets are the lead's own, set before the reader exists. They may get stricter. Loosening one needs a reason written here.

**Against SimpleMD 0.5.0, measured in turn on this Mac ([how](bench/old-app/README.md)):** readable 3 times as fast (159 ms against 474 from launch), 3.5 times less memory with one file (54 MiB against 191), 10 times less with a 5 MB file (68 against 698), 38 times smaller (7.2 MB against 274 on December 30). These are from the Metal build. The processor has drawn the Mac version since December 27: 45 MiB at rest with one file and 59 with 5 MB, and an opening peak near 30 MiB instead of 152. The old app ran as a renamed, re-signed copy in its test mode: no updater, login item or system recent list. Its complete feature list is still ahead of ours.

| Metric | How | Target | Now |
| --- | --- | --- | --- |
| **Never loses a word** | | | |
| Bytes kept on open and save | old byte fixtures, corpus, random files | 100%, no exceptions | 120 of 120 real files through the app (CRLF, BOM, tags and rights too), 51 of 51 fixtures and corpus files |
| Random edits, undo all, redo all | property test against a plain string | 0 differences in 10,000,000 edits | 0 in 1,116,000 (`pkg/text`) |
| Kill during save | crash at every step of a save | old or new file, never a mix, 100% | every step on a simulated disk, plus 10,240 real kills around saves: never a mix |
| Typing lost after a kill or power cut | kill at 10,000 random moments | nothing; at most 10 ms of typing | mixed work in three documents, 58,000 kills on 58 seeds: all 938,676 acknowledged states came back. These never reached the 13 rarer ways to lose or mix up text that a reviewer found on December 26, such as typing on after a failed Save As. Those are fixed with a test each. A second reviewer, stopped halfway on December 27, found five more, such as a merge into the wrong file after a rename and a lost edit after undo plus a kill. Those are fixed with a test each too. The last review, by a fresh Claude on December 27, went through opening, editing, saving, recovery and closing and reproduced five more: Undo writing an earlier note over a different one that took its name, a draft taking the tab of a file opened from Finder, a disk check that never answers blocking Save As, drafts not mentioned when their folder has the wrong rights, and Quit refused when recovery is broken but the text is saved. All five are fixed with a test each. A second fresh reader checked those fixes and found two gaps (Undo after Move, Revert or Use Disk, and the same Save As chosen twice), fixed with a test each. A disk that stops answering no longer keeps the process alive after Quit. On December 29 and 30 four more independent reviews looked mainly at other programs that write the same file. They found more rare losses, all fixed with a test each, and the last review ended clean by a bar fixed beforehand. Known and accepted: a program that replaces a line in its place, or writes an older text while the app is closed, can still win without a notice. Written after 0.06 ms, fully flushed after 5.1 ms (p95). A real power cut can't be tested |
| Two writers, conflict and merge | `verify` model plus old cases | no reachable loss | in 11,200,000 mixed steps on 224 seeds: no reachable loss. No `verify` model |
| Text input: emoji, dead keys, CJK, dictation | in process, then by hand | every case exact | 200,000 random input-method steps on two seeds, 0 differences; 5 MB in one commit. In process only: a real keyboard, dictation and candidate windows still need a person |
| **Fast** | | | |
| Key to screen | the system's shown-at time, then a 240 fps video | median under 10 ms | 21.5 ms, the same as a bare window. Display sync off with 2 drawables reports 4 to 5 ms: **unproven until filmed** |
| Document work per typed character, p95 | 50 MB file, after 100,000 scattered edits | under 0.05 ms | **0.002 ms** (`pkg/text`) |
| Typing, 5 MB file, p95 to drawn frame | 100 keys at start, middle, end | under 2 ms | our work at most **0.47 ms**; with the wait for the GPU at most 2.20 ms (offscreen) |
| Typing, 50 MB file, p95 | same | under 2 ms | same run: at most 0.47 ms and 2.20 ms |
| Typing after 100,000 scattered edits | same | under 2 ms | same run: at most 0.47 ms and 2.20 ms |
| Typing in the running app, key to finished frame | 3 runs of 40 posted keys, pooled p95, 900 points wide, display delay excluded | under 2 ms | [CPU trial](pkg/paint/NUMBERS.md#posted-keys-on-december-27). 10 KiB fell from 2.36 to 2.13 ms and missed. The 10 MiB paragraph fell from 2.003 to 1.42 ms. The final repeat was blocked. On December 28, measured in turn with the build before it and in one run for both, 10 KiB went from 1.47 to 0.93 ms and met the target, 1 KiB from 3.22 to 2.43, 1 MiB from 2.92 to 2.50 and 10 MiB from 8.46 to 7.03. Thousands of nested brackets took 11 ms in the earlier test. |
| Scroll, 5 MB file, p95 frame | Read and Source | under 4 ms | [Read at 120 Hz](pkg/paint/NUMBERS.md#window-scrolling), median p95 over five runs, 3.70 ms for Metal and 2.00 ms for CPU. Both had 0 late requests of 600 through readiness. Source 1.7 ms offscreen in the earlier prototype. |
| Markdown, full parse of 5 MB | prose, tables, READMEs; 100 runs | under 5 ms | **1.5 to 2.7 ms** on all cores, p95 at most 4.1 (`pkg/markdown`); GitHub's `cmark-gfm` 38 to 204 ms on the same files |
| Markdown after one typed character, 5 MB | 11 kinds of place | p95 under 0.05 ms in ordinary blocks | 0.004 to 0.027 ms; 0.19 in a label used 1,000 times; one 5 MB line 0.08 (was 3.8), a fence that opens before everything 0.40 and closes again 0.01 (were 3.0 and 6.8), 5,000 footnotes 0.13; 330,472 random edits gave the same tree as a fresh parse |
| Cold start to readable text | 20 alternating packaged launches per version, 1,300 bytes | within 25 ms of an empty AppKit window with a title bar (until December 30: under 120 ms and within 20 ms of a window without one) | [Missed](pkg/paint/NUMBERS.md#opening-a-note). Median / p95 in ms went from 131.55 / 146.67 on the starting Metal default to 139.07 / 161.27 on the CPU. The new Metal path took 125.41 / 137.57. On December 28 still 137.82 / 162.94, beside 91.24 / 105.29 for a bare AppKit window in the same rounds. On December 29 135.01 / 160.45 with existing settings and 149.79 / 173.17 on a first start, beside 89.86 / 106.87 and 89.15 / 105.91. On December 30 about 141 / 158 with existing settings and 155 / 169 on a first start. An empty window with a title bar takes about 121 on this Mac, so 120 can't be reached with one. That is why the target changed. With existing settings we are 20 above it, on a first start 34. |
| Warm open to readable text | 20 opens | under 16 ms (old gate 150) | 4.13 to 5.12 ms to the first screen for 5 and 50 MB, three opens each. |
| First screen of a 20 MB file | 20 opens | under 16 ms, app running (old gate 200) | 4.13 to 4.56 ms for 50 MB, three opens. The 20 MB trial remains open. |
| Switch to an open tab, 100,000 characters | 20 switches | under 8 ms (old gate 50) | On caa6ea0, 2.69 ms median, 7.42 ms p95 to GPU completion. 19 of 20 under 8 ms, maximum 11.14 ms. |
| Switch to an open tab | 270 directed switches among ten sample files | under 4 ms at p95 through submission | [One window](pkg/paint/NUMBERS.md#one-window-compared-with-native-tabs) took 3.84 ms CPU and 5.67 ms Metal in the lighter run. Both missed under heavier load at 9.10 and 9.22 ms. The prior native window test took 18.68 ms CPU and 18.07 ms Metal through readiness. On December 28 a numbered shortcut to the finished frame took 3.47 ms at p95 with 10 KiB notes and 2.57 with 1 MiB, before that day's work 31.84 and 31.32. |
| Find in 5 MB, first match shown | literal and pattern | under 1 ms and under 10 ms | First hit at byte 18, median GPU completion 2.36 ms literal and 2.56 ms pattern on caa6ea0, three runs each. Literal missed. No physical display timing. In the editor, a whole search of a 10 MB note took 242 ms on the Mac on December 30, before 800. It runs beside the page on all three systems. With 100 MiB the longest hold of the page fell from 652 to 0.36 ms on Linux and from 300 to 10 under Wine. |
| **Light** | | | |
| Memory at rest | Each tab displayed before 2.2 s idle | under 60 MB for one, 80 MiB for ten, 120 MiB for 100 | [One window](pkg/paint/NUMBERS.md#one-window-compared-with-native-tabs) peaked across two rest samples at 54.61 MiB CPU and 75.91 Metal for ten, 76.11 and 85.19 for 100. [Native tabs](pkg/paint/NUMBERS.md#ten-native-tabs) used 167.94 and 178.27 for ten. The earlier single page used 46 MiB. [Scrolling 5 MB](pkg/paint/NUMBERS.md#window-scrolling) used 68.05 MiB on CPU and 192.19 on Metal. |
| Energy while scrolling | Process mJ per 120 requests at 120 Hz | below Metal | [CPU and Metal](pkg/paint/NUMBERS.md#window-scrolling), respectively, 535 and 1634 on prose, 1282 and 1646 on code and tables, 515 and 619 on 5 MB. Whole-GPU readings include other apps. The Mac now defaults to the CPU. Energy has not been retested. |
| Idle processor use | 60 s, window open | 0 wake-ups we cause | reader at most 0.07% of one core, editor 0.03% once the caret stops blinking, measuring included |
| App size, installed | all files | under 30 MB | **7.2 MB**, without Quick Look. It was 3.7 on December 25 and 6.3 on December 28 |
| **Correct** | | | |
| CommonMark spec examples | official file | all | **652 of 652** |
| GitHub dialect examples and real READMEs | official file, old corpus, real files | all, or named with a reason | **672 of 672** examples; 672 real files from this Mac the same as `cmark-gfm`; 34 of 41 saved github.com pages, the other 7 for named reasons. Exported HTML against the same 41: words the same on 35, lists and headings on 41, code on 40, tables on 36; the rest named in the proof |
| Math, diagram types, code languages | old app's list, then rivals' | at least the longest list | The [third diagram trial](pkg/diagram/THIRD.md) covers 33 families. In the new 150 across ten families, Blood drew 103 with 102 clean. Pele drew 149 with 114 clean. Blood won 39 of 90 anonymous comparisons. On December 29, after repairs aimed at the 150 of a later trial, all of them drew and 149 were clean, so those are no longer unseen. Before the last repairs two fresh judges preferred Blood in 22 and 16 of 30 anonymous pairs. Chains of 50 and 500 nodes took 0.059 and 0.624 ms. Code languages 73 of 73: 95.3% of characters colored right in the top 20, 89.1% in the other 53. Of 3,277 formula candidates from 60 projects kept aside, 2,933 are drawn and exported. The rest show their source, some because the excerpt is broken. Of 3,879 code blocks there, 47 have no color |
| Hostile documents | fuzzing, old security cases | no crash, no script, no blocked load | 7 kinds of hostile file: no crash, no script, no request, at most 0.29 s and 70 MB. No fuzzing of the whole app yet |
| **For everyone** | | | |
| VoiceOver: read, move, edit, hear changes | checklist, by hand | every step | text area answers correctly in process; not heard by a person yet |
| Everything by keyboard | walk every command | 100% | 108 menu items walked. 58 shortcuts, 40 palette matches, 3 recent paths, 7 menu only. Execution of every command by keyboard remains open. |
| Contrast and larger text | every theme | WCAG AA in all themes | **met** in all eight: lowest 4.51 (AA asks for 4.5) |
| **Complete** | | | |
| Feature checks that work | [Proof map](FEATURES.md) | 1,709 of 1,709 | 1,657 works, 45 partly, 7 missing. Another 104 (42 more than on December 28) are for other platforms or describe how the old app works inside. Missing means no mapped proof; many of those work but nobody has shown it. Excludes 109 old internals. |
| MDX parser | [Frozen public documents](pkg/page/MDX.md) against 0.5.0 | All ranges and syntax | First held run 280 of 288 exact with syntax. Fixture correction and repeat 281 of 288, with 2,100 of 2,106 ranges matched. After excluding duplicates and development content, 270 of 277 exact with syntax. After inspecting the seven differences, the regression run matched all 277 files and 2,026 ranges including syntax. All 40 development files matched. |
| MDX editing | 200 alternating pairs on 5 MB of prose, p95 | As fast as Markdown | [Edit cost](pkg/page/MDX.md#edit-cost-on-5-mb-of-prose) at 3bd0718. Replacement and incremental parse took 8,625 ns for MDX and 8,708 for Markdown. The worst offscreen app work p95 was 1.69 ms for MDX, 0.72 for Markdown. Both exceeded 2 ms with GPU wait. Large JSX documents remain unmeasured. |
| MDX display and safety | [Projects and portable rendering](pkg/page/MDX.md#portable-rendering-and-the-third-project-trial) | All authored content, no document code runs | **Partly**. On the previous 50 pages, the base kept 27, the second reader 28 and the third 40. One pass on ten more projects kept 31 of 50. Four misses need live examples. The other 15 include pictures, property fields and captions. Local import and first screen checks passed on Linux. On December 29 a [larger trial](pkg/page/MDX-PROJECTS.md) passed 2,059 of 3,607 held pages (57%) and 2,805 of 3,624 open ones. Many of the rest need their own code to run. |
| HTML | [60 README comparisons](pkg/page/MDX.md#pictures-and-readmes) | Preserve structure offline | **Partly**. List structures agree on all 60. Explicit alignment counts differ on six, down from eight on the joined base. The 22 old list differences and 11 alignment differences were checked against github.com. Links and offline images still differ. |
| Clipboard | [Private pasteboard](pkg/page/MDX.md#clipboard) | Markdown, HTML and RTF | **Partly**. The private board returned all three formats. Textutil dropped HTML list bullets. RTF tables use tabs. No receiving app was opened. |

## One keystroke to a finished frame, December 31

At 100 KB, the slowest of 1,080 edits took 3.58 ms. That opened a code fence in the middle of a note with Side by side on. All edits came in under the 8 ms cutoff for this size, so the editing code stayed as measured. At 1 MB, closing a component in the middle took 8.30 ms at the median in Live Preview and peaked at 14.24 ms in Source.

Each cell gives **median / worst in milliseconds** for 30 repetitions. Live means Live Preview and Side means Side by side. The notes use decimal KB. Typing the third backtick opened a Markdown fence. Typing `>` finished `</Callout>` in MDX. The controls added an `x` to prose in each format. Undo returned the note to its starting text between keys.

The clock started at the scripted key event and stopped after drawing the first edited frame on the CPU at 900 by 640 points. Each run checked the frame length, caret, editing mode and final text. The measurement excludes physical keyboard and display latency.

| KB | Mode | Position | Letter in Markdown | Open fence | Letter in MDX | Close component |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 10 | Source | top | 0.24/0.36 | 0.85/0.96 | 0.23/0.75 | 0.27/0.50 |
| 10 | Source | middle | 0.22/0.32 | 0.79/1.04 | 0.30/0.37 | 0.27/1.71 |
| 10 | Source | end | 0.22/0.39 | 0.18/0.27 | 0.29/0.34 | 0.25/0.29 |
| 10 | Live | top | 0.27/0.64 | 1.73/6.56 | 0.42/0.61 | 1.95/3.77 |
| 10 | Live | middle | 0.31/0.37 | 1.29/4.57 | 0.39/0.46 | 2.03/2.38 |
| 10 | Live | end | 0.28/0.41 | 0.61/2.07 | 0.51/0.70 | 1.83/2.16 |
| 10 | Side | top | 0.40/0.75 | 1.72/4.39 | 0.33/0.41 | 1.02/1.13 |
| 10 | Side | middle | 0.39/0.51 | 1.82/3.60 | 0.35/0.40 | 1.29/2.34 |
| 10 | Side | end | 0.36/1.21 | 1.07/2.35 | 0.48/0.59 | 1.91/2.72 |
| 100 | Source | top | 0.39/0.78 | 1.50/2.76 | 0.25/0.28 | 0.47/0.53 |
| 100 | Source | middle | 0.24/0.30 | 0.86/1.53 | 0.20/0.24 | 0.45/0.60 |
| 100 | Source | end | 0.20/0.33 | 0.19/0.25 | 0.48/0.60 | 0.46/0.55 |
| 100 | Live | top | 0.27/0.37 | 1.60/3.42 | 0.33/0.42 | 1.71/2.04 |
| 100 | Live | middle | 0.28/0.36 | 1.27/2.99 | 0.36/0.49 | 2.14/2.40 |
| 100 | Live | end | 0.28/0.45 | 0.65/1.52 | 0.78/0.87 | 2.01/2.16 |
| 100 | Side | top | 0.31/0.39 | 1.46/3.05 | 0.29/0.42 | 1.49/1.73 |
| 100 | Side | middle | 0.35/0.48 | 1.77/3.58 | 0.35/0.39 | 1.53/2.31 |
| 100 | Side | end | 0.32/1.07 | 0.94/1.90 | 0.72/1.88 | 2.12/2.37 |
| 1000 | Source | top | 0.24/0.30 | 2.04/2.13 | 0.26/0.33 | 3.13/3.35 |
| 1000 | Source | middle | 0.23/0.48 | 2.11/2.48 | 0.24/0.30 | 3.26/14.24 |
| 1000 | Source | end | 0.24/1.76 | 0.21/0.41 | 4.31/4.69 | 5.10/5.59 |
| 1000 | Live | top | 0.28/0.33 | 2.53/4.23 | 0.33/0.38 | 4.29/4.67 |
| 1000 | Live | middle | 0.28/0.42 | 2.49/3.79 | 0.46/0.68 | 8.30/10.48 |
| 1000 | Live | end | 0.34/0.59 | 0.78/1.67 | 4.14/4.46 | 6.15/6.74 |
| 1000 | Side | top | 0.29/0.36 | 2.52/3.96 | 0.35/0.41 | 4.38/4.61 |
| 1000 | Side | middle | 0.46/0.69 | 3.85/6.00 | 0.44/0.55 | 5.43/7.10 |
| 1000 | Side | end | 0.42/1.78 | 1.56/2.75 | 4.38/6.70 | 5.23/6.18 |

The [raw samples](bench/structural-keys.jsonl) came from one release build of `6eda1694` on the M4 Pro. One-minute load averaged 7.10 at the start and 6.87 at the end. To repeat the run from `blood/`, use `~/.t3/projects/simple-md-blood/heavy 420 python3 -B app/proof/structural_keys.py`.

## Compare with Last Commit while writing, December 31

With a 100 KB note, the median across all key presses was 0.470 ms with comparison off and 0.447 ms with it on. Two of the 36 pairs exceeded the 0.3 ms allowance. Both closed an MDX component at the end of the note. The median rose by 0.326 ms in Live Preview and 0.313 ms in Side by side.

I repeated both cases six times each, alternating which setting went first. Across 180 keys per setting the median rose 0.073 ms in Live Preview and fell 0.027 ms in Side by side. One Live pair still cost 0.482 ms extra. The same repeats for the largest increase at 10 KB and 1 MB gave increases of 0.060 and 0.059 ms. One-minute load ranged from 3.89 to 5.01 during the repeats. The records with a `pair` number are these repeats.

Each cell gives median milliseconds with comparison **off / on**, pooling the top, middle and end of the note. Each position had 30 repetitions per setting. The 1 MB Live Preview case for an ordinary MDX letter at the end had the largest increase, 1.263 ms. One-minute load ranged from 7.37 to 23.72 during the three runs.

| KB | Mode | Letter in Markdown | Open fence | Letter in MDX | Close component |
| ---: | --- | ---: | ---: | ---: | ---: |
| 10 | Source | 0.198/0.216 | 0.846/1.025 | 0.194/0.219 | 0.178/0.203 |
| 10 | Live | 0.219/0.241 | 1.053/0.964 | 0.420/0.388 | 1.461/1.476 |
| 10 | Side | 0.312/0.340 | 1.478/1.482 | 0.361/0.342 | 1.202/1.278 |
| 100 | Source | 0.161/0.160 | 0.785/0.845 | 0.241/0.196 | 0.442/0.426 |
| 100 | Live | 0.232/0.209 | 1.382/1.374 | 0.340/0.374 | 2.170/2.405 |
| 100 | Side | 0.235/0.236 | 1.637/1.597 | 0.363/0.268 | 1.558/1.539 |
| 1000 | Source | 0.234/0.219 | 2.004/1.880 | 0.249/0.253 | 3.097/3.291 |
| 1000 | Live | 0.266/0.267 | 2.415/2.583 | 0.362/0.370 | 6.169/4.843 |
| 1000 | Side | 0.350/0.349 | 2.885/2.784 | 0.340/0.369 | 4.088/4.460 |

Run `~/.t3/projects/simple-md-blood/heavy 360 python3 -B app/proof/structural_keys.py --git 100000` from `blood/`. Repeat with `10000` and `1000000`, adding `--reuse` to keep the same instrumented release build. The [samples](bench/git-keys.jsonl) used `cf7b8e63` on the M4 Pro. The runs alternated which setting went first. Each pair used the same note with a one-word change since the last commit. The driver checked for marks before the first key and again after the last undo.

These timings end at the first edited CPU frame. After 180 ms without another edit, the UI copies the current bytes and a worker compares them with the commit. The timings exclude that later work and physical display delay. See the marks in [light](pictures/git-light.png) and [dark](pictures/git-dark.png) appearances.

## What no test here can show

Taste, trust and habit. Pictures side by side, and Jonathan using it every day, decide those. We also start on one platform, so any rival on Windows or Linux beats us there for now.
