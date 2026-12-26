# Scoreboard: the best Markdown editor, by measurement

Jonathan's goal (2026-12-26): "use Blood to make the single best MD editor ever made in every measurable metric."

A row is **won** only when the same test, on the same Mac and the same files, has run for us and for every rival that can do the job, and we are ahead or tied at a perfect score. Until then it is open. We never claim a win from a published number, a prototype or a guess. A row we lose stays here, with the reason.

Rivals: SimpleMD 0.5.0 (Electron) first, because it is the app we replace. Then the strongest in each field: native Markdown apps, live-preview apps, and fast general editors. First list: iA Writer, Typora, Obsidian, Bear, MarkEdit, BBEdit, Sublime Text, Zed and VS Code. Versions get fixed before the first comparison. Nothing is installed on Jonathan's Mac for this without asking.

Why each target is where it is: [LIMITS.md](LIMITS.md). The targets are the lead's own, set before the reader exists. They may get stricter. Loosening one needs a reason written here.

**Against SimpleMD 0.5.0, measured in turn on this Mac ([how](bench/old-app/README.md)):** readable 2.7 times as fast (175 ms against 475 from launch), 4.4 times less memory with one file (46 MiB against 203), 11 times less with a 5 MB file (65 against 744), 74 times smaller (3.7 MB against 274). The old app ran as a renamed, re-signed copy in its test mode: no updater, login item or system recent list. Its complete feature list is still ahead of ours.

| Metric | How | Target | Now |
| --- | --- | --- | --- |
| **Never loses a word** | | | |
| Bytes kept on open and save | old byte fixtures, corpus, random files | 100%, no exceptions | 120 of 120 real files through the app (CRLF, BOM, tags and rights too), 51 of 51 fixtures and corpus files |
| Random edits, undo all, redo all | property test against a plain string | 0 differences in 10,000,000 edits | 0 in 1,116,000 (`pkg/text`) |
| Kill during save | crash at every step of a save | old or new file, never a mix, 100% | every step on a simulated disk, plus 10,240 real kills around saves: never a mix |
| Typing lost after a kill or power cut | kill at 10,000 random moments | nothing; at most 10 ms of typing | mixed work in three documents, 9,000 kills on nine seeds: all 163,360 acknowledged states came back. Written after 0.06 ms, fully flushed after 5.1 ms (p95). A real power cut can't be tested |
| Two writers, conflict and merge | `verify` model plus old cases | no reachable loss | in 1,800,000 mixed steps on 36 seeds: no reachable loss. No `verify` model |
| Text input: emoji, dead keys, CJK, dictation | in process, then by hand | every case exact | 200,000 random input-method steps on two seeds, 0 differences; 5 MB in one commit. In process only: a real keyboard, dictation and candidate windows still need a person |
| **Fast** | | | |
| Key to screen | the system's shown-at time, then a 240 fps video | median under 10 ms | 21.5 ms, the same as a bare window. Display sync off with 2 drawables reports 4 to 5 ms: **unproven until filmed** |
| Document work per typed character, p95 | 50 MB file, after 100,000 scattered edits | under 0.05 ms | **0.002 ms** (`pkg/text`) |
| Typing, 5 MB file, p95 to drawn frame | 100 keys at start, middle, end | under 2 ms | our work at most **0.47 ms**; with the wait for the GPU at most 2.20 ms (offscreen) |
| Typing, 50 MB file, p95 | same | under 2 ms | same run: at most 0.47 ms and 2.20 ms |
| Typing after 100,000 scattered edits | same | under 2 ms | same run: at most 0.47 ms and 2.20 ms |
| Scroll, 5 MB file, p95 frame | Read and Source | under 4 ms | [Read at 120 Hz](pkg/paint/NUMBERS.md#window-scrolling), median p95 over five runs, 3.70 ms for Metal and 2.00 ms for CPU. Both had 0 late requests of 600 through readiness. Source 1.7 ms offscreen in the earlier prototype. |
| Markdown, full parse of 5 MB | prose, tables, READMEs; 100 runs | under 5 ms | **1.5 to 2.7 ms** on all cores, p95 at most 4.1 (`pkg/markdown`); GitHub's `cmark-gfm` 38 to 204 ms on the same files |
| Markdown after one typed character, 5 MB | 11 kinds of place | p95 under 0.05 ms in ordinary blocks | 0.004 to 0.027 ms; 0.19 in a label used 1,000 times; **missed:** 3.8 in one 5 MB line, 7.1 when a fence opens before everything |
| Cold start to readable text | 20 starts | under 120 ms (old gate 800) | **Missed.** [20 alternating pairs](pkg/paint/NUMBERS.md#launch-stages) including spawn, Metal 163.47 ms and CPU 162.64 ms. The order reversed in an earlier series. AppKit initialization alone took about 62 ms. |
| Warm open to readable text | 20 opens | under 16 ms (old gate 150) | 4.13 to 5.12 ms to the first screen for 5 and 50 MB, three opens each. |
| First screen of a 20 MB file | 20 opens | under 16 ms, app running (old gate 200) | 4.13 to 4.56 ms for 50 MB, three opens. The 20 MB trial remains open. |
| Switch to an open tab, 100,000 characters | 20 switches | under 8 ms (old gate 50) | On caa6ea0, 2.69 ms median, 7.42 ms p95 to GPU completion. 19 of 20 under 8 ms, maximum 11.14 ms. |
| Find in 5 MB, first match shown | literal and pattern | under 1 ms and under 10 ms | First hit at byte 18, median GPU completion 2.36 ms literal and 2.56 ms pattern on caa6ea0, three runs each. Literal missed. No physical display timing. |
| **Light** | | | |
| Memory, one file and ten files | macOS memory footprint, 2 s after the last frame, and while typing | under 60 MB and under 100 MB at rest | one page 46 MiB and ten files in ten tabs **76 MiB** (was 181): **met**. 5 MB file **missed**: 69 MiB at rest and 183 while scrolling (was 267). [By owner](pkg/page/NUMBERS.md#metal-memory-by-owner), [tabs](pkg/page/NUMBERS.md#paired-launch-and-hidden-tab-costs). [Five-run comparison](pkg/paint/NUMBERS.md#window-scrolling) on 5 MB, median scroll footprint 68.05 MiB for CPU and 192.19 for Metal. |
| Energy while scrolling | Process mJ per 120 requests at 120 Hz | below Metal | [CPU and Metal](pkg/paint/NUMBERS.md#window-scrolling), respectively, 535 and 1634 on prose, 1282 and 1646 on code and tables, 515 and 619 on 5 MB. Whole-GPU readings include other apps. Metal remains the default. |
| Idle processor use | 60 s, window open | 0 wake-ups we cause | reader at most 0.07% of one core, editor 0.03% once the caret stops blinking, measuring included |
| App size, installed | all files | under 30 MB | **3.3 MB**, without Quick Look |
| **Correct** | | | |
| CommonMark spec examples | official file | all | **652 of 652** |
| GitHub dialect examples and real READMEs | official file, old corpus, real files | all, or named with a reason | **672 of 672** examples; 672 real files from this Mac the same as `cmark-gfm`; 34 of 41 saved github.com pages, the other 7 for named reasons |
| Math, diagram types, code languages | old app's list, then rivals' | at least the longest list | diagrams 17 of the old app's 33. [Packet, Kanban and Sankey](pkg/diagram/RESULT.md) matched the checked data for 26 of 32 applicable examples. Earlier set follows. 150 unseen examples: **126 drawn without a fault**, 140 drawn at all; old app 121 and 145 (historical judge before the activation checks). 50 nodes laid out in 0.067 ms. Code languages 73 of 73: 95.3% of characters colored right in the top 20, 89.1% in the other 53. Common math drawn |
| Hostile documents | fuzzing, old security cases | no crash, no script, no blocked load | 7 kinds of hostile file: no crash, no script, no request, at most 0.29 s and 70 MB. No fuzzing of the whole app yet |
| **For everyone** | | | |
| VoiceOver: read, move, edit, hear changes | checklist, by hand | every step | text area answers correctly in process; not heard by a person yet |
| Everything by keyboard | walk every command | 100% | 108 menu items walked. 58 shortcuts, 40 palette matches, 3 recent paths, 7 menu only. Execution of every command by keyboard remains open. |
| Contrast and larger text | every theme | WCAG AA in all themes | **met** in all eight: lowest 4.51 (AA asks for 4.5) |
| **Complete** | | | |
| Feature checks that work | [Proof map](FEATURES.md) | 1,813 of 1,813 | 109 works, 139 partly, 1,536 missing, 29 other platform. Of the missing, 1,510 lack a mapped proof and 26 are Vim checks. Excludes 109 old internals. |
| MDX parser | [Frozen public documents](pkg/page/MDX.md) against 0.5.0 | All ranges and syntax | First held run 280 of 288 exact with syntax. Fixture correction and repeat 281 of 288, with 2,100 of 2,106 ranges matched. After excluding duplicates and development content, 270 of 277 exact with syntax. After inspecting the seven differences, the regression run matched all 277 files and 2,026 ranges including syntax. All 40 development files matched. |
| MDX editing | 200 alternating pairs on 5 MB of prose, p95 | As fast as Markdown | MDX 0.00933 ms, Markdown 0.00975 ms for text replacement and incremental parse. Full key to screen timing remains open. |
| MDX display and safety | [Reader comparison](pkg/page/pictures/mdx/components.png), app/proof/mdx, mdx_output.py and hostile.py | Static content and editable fallback | Children, static attributes, expressions, module disclosure, diagnostics, JSX comments and deep fallback tested. No component execution observed. The 120 layout cases agree on text, controls and card grouping. [The sample](pkg/page/MDX.md#component-layout-december-26) passed on 62 of 62 pages with named tags. Ten more had none. **Partly**. Cards with fences or tables still stack. Exact spacing and full editing parity remain open. |

## What no test here can show

Taste, trust and habit. Pictures side by side, and Jonathan using it every day, decide those. We also start on one platform, so any rival on Windows or Linux beats us there for now.
