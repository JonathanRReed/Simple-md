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
| Typing lost after a kill or power cut | kill at 10,000 random moments | nothing; at most 10 ms of typing | mixed work in three documents, 26,000 kills on 26 seeds: all 435,365 acknowledged states came back. These never reached the 13 rarer ways to lose or mix up text that a reviewer found on December 26, such as typing on after a failed Save As. Those are fixed with a test each. A second reviewer, stopped halfway on December 27, found five more, such as a merge into the wrong file after a rename and a lost edit after undo plus a kill. Those are fixed with a test each too. The last review, by a fresh Claude on December 27, went through opening, editing, saving, recovery and closing and reproduced five more: Undo writing an earlier note over a different one that took its name, a draft taking the tab of a file opened from Finder, a disk check that never answers blocking Save As, drafts not mentioned when their folder has the wrong rights, and Quit refused when recovery is broken but the text is saved. All five are fixed with a test each. A second fresh reader checked those fixes and found two gaps (Undo after Move, Revert or Use Disk, and the same Save As chosen twice), fixed with a test each. A disk that stops answering no longer keeps the process alive after Quit. Written after 0.06 ms, fully flushed after 5.1 ms (p95). A real power cut can't be tested |
| Two writers, conflict and merge | `verify` model plus old cases | no reachable loss | in 5,200,000 mixed steps on 104 seeds: no reachable loss. No `verify` model |
| Text input: emoji, dead keys, CJK, dictation | in process, then by hand | every case exact | 200,000 random input-method steps on two seeds, 0 differences; 5 MB in one commit. In process only: a real keyboard, dictation and candidate windows still need a person |
| **Fast** | | | |
| Key to screen | the system's shown-at time, then a 240 fps video | median under 10 ms | 21.5 ms, the same as a bare window. Display sync off with 2 drawables reports 4 to 5 ms: **unproven until filmed** |
| Document work per typed character, p95 | 50 MB file, after 100,000 scattered edits | under 0.05 ms | **0.002 ms** (`pkg/text`) |
| Typing, 5 MB file, p95 to drawn frame | 100 keys at start, middle, end | under 2 ms | our work at most **0.47 ms**; with the wait for the GPU at most 2.20 ms (offscreen) |
| Typing, 50 MB file, p95 | same | under 2 ms | same run: at most 0.47 ms and 2.20 ms |
| Typing after 100,000 scattered edits | same | under 2 ms | same run: at most 0.47 ms and 2.20 ms |
| Typing in the running app, key to finished frame | 40 posted keys, p95, 900 points wide, display delay not included | under 2 ms | [Missed](pkg/paint/NUMBERS.md#posted-keys-and-frame-completion). 10 KB took 2.67 ms on the CPU and 5.33 with Metal. One 10 MiB paragraph took 1.46 and 3.31 after its fix, thousands of nested brackets 11 for the whole frame, of which the parser takes 0.23 |
| Scroll, 5 MB file, p95 frame | Read and Source | under 4 ms | [Read at 120 Hz](pkg/paint/NUMBERS.md#window-scrolling), median p95 over five runs, 3.70 ms for Metal and 2.00 ms for CPU. Both had 0 late requests of 600 through readiness. Source 1.7 ms offscreen in the earlier prototype. |
| Markdown, full parse of 5 MB | prose, tables, READMEs; 100 runs | under 5 ms | **1.5 to 2.7 ms** on all cores, p95 at most 4.1 (`pkg/markdown`); GitHub's `cmark-gfm` 38 to 204 ms on the same files |
| Markdown after one typed character, 5 MB | 11 kinds of place | p95 under 0.05 ms in ordinary blocks | 0.004 to 0.027 ms; 0.19 in a label used 1,000 times; one 5 MB line 0.08 (was 3.8), a fence that opens before everything 0.40 and closes again 0.01 (were 3.0 and 6.8), 5,000 footnotes 0.13; 330,472 random edits gave the same tree as a fresh parse |
| Cold start to readable text | Ten alternating launches per variant | under 120 ms and within 20 ms of bare AppKit | [Missed](pkg/paint/NUMBERS.md). In 34 alternating starts bare AppKit took 91.48 ms, CPU 148.14 and Metal 141.97. Inside bundles, a titled AppKit window took 168.83 ms and the CPU reader took 205.82. |
| Warm open to readable text | 20 opens | under 16 ms (old gate 150) | 4.13 to 5.12 ms to the first screen for 5 and 50 MB, three opens each. |
| First screen of a 20 MB file | 20 opens | under 16 ms, app running (old gate 200) | 4.13 to 4.56 ms for 50 MB, three opens. The 20 MB trial remains open. |
| Switch to an open tab, 100,000 characters | 20 switches | under 8 ms (old gate 50) | On caa6ea0, 2.69 ms median, 7.42 ms p95 to GPU completion. 19 of 20 under 8 ms, maximum 11.14 ms. |
| Switch to an open tab | 270 directed switches among ten sample files | under 4 ms at p95 through submission | [One window](pkg/paint/NUMBERS.md#one-window-compared-with-native-tabs) took 3.84 ms CPU and 5.67 ms Metal in the lighter run. Both missed under heavier load at 9.10 and 9.22 ms. The prior native window test took 18.68 ms CPU and 18.07 ms Metal through readiness. |
| Find in 5 MB, first match shown | literal and pattern | under 1 ms and under 10 ms | First hit at byte 18, median GPU completion 2.36 ms literal and 2.56 ms pattern on caa6ea0, three runs each. Literal missed. No physical display timing. |
| **Light** | | | |
| Memory at rest | Each tab displayed before 2.2 s idle | under 60 MB for one, 80 MiB for ten, 120 MiB for 100 | [One window](pkg/paint/NUMBERS.md#one-window-compared-with-native-tabs) peaked across two rest samples at 54.61 MiB CPU and 75.91 Metal for ten, 76.11 and 85.19 for 100. [Native tabs](pkg/paint/NUMBERS.md#ten-native-tabs) used 167.94 and 178.27 for ten. The earlier single page used 46 MiB. [Scrolling 5 MB](pkg/paint/NUMBERS.md#window-scrolling) used 68.05 MiB on CPU and 192.19 on Metal. |
| Energy while scrolling | Process mJ per 120 requests at 120 Hz | below Metal | [CPU and Metal](pkg/paint/NUMBERS.md#window-scrolling), respectively, 535 and 1634 on prose, 1282 and 1646 on code and tables, 515 and 619 on 5 MB. Whole-GPU readings include other apps. Metal remains the default. |
| Idle processor use | 60 s, window open | 0 wake-ups we cause | reader at most 0.07% of one core, editor 0.03% once the caret stops blinking, measuring included |
| App size, installed | all files | under 30 MB | **4.8 MB**, without Quick Look |
| **Correct** | | | |
| CommonMark spec examples | official file | all | **652 of 652** |
| GitHub dialect examples and real READMEs | official file, old corpus, real files | all, or named with a reason | **672 of 672** examples; 672 real files from this Mac the same as `cmark-gfm`; 34 of 41 saved github.com pages, the other 7 for named reasons. Exported HTML against the same 41: words the same on 35, lists and headings on 41, code on 40, tables on 36; the rest named in the proof |
| Math, diagram types, code languages | old app's list, then rivals' | at least the longest list | The [third diagram trial](pkg/diagram/THIRD.md) covers 33 families. In the new 150 across ten families, Blood drew 103 with 102 clean. Pele drew 149 with 114 clean. Blood won 39 of 90 anonymous comparisons. Chains of 50 and 500 nodes took 0.059 and 0.624 ms. Code languages 73 of 73: 95.3% of characters colored right in the top 20, 89.1% in the other 53. Common math drawn |
| Hostile documents | fuzzing, old security cases | no crash, no script, no blocked load | 7 kinds of hostile file: no crash, no script, no request, at most 0.29 s and 70 MB. No fuzzing of the whole app yet |
| **For everyone** | | | |
| VoiceOver: read, move, edit, hear changes | checklist, by hand | every step | text area answers correctly in process; not heard by a person yet |
| Everything by keyboard | walk every command | 100% | 108 menu items walked. 58 shortcuts, 40 palette matches, 3 recent paths, 7 menu only. Execution of every command by keyboard remains open. |
| Contrast and larger text | every theme | WCAG AA in all themes | **met** in all eight: lowest 4.51 (AA asks for 4.5) |
| **Complete** | | | |
| Feature checks that work | [Proof map](FEATURES.md) | 1,754 of 1,754 | 1,014 works, 166 partly, 574 missing. Another 59 are for other platforms or describe how the old app works inside. Missing means no mapped proof; many of those work but nobody has shown it. Excludes 109 old internals. |
| MDX parser | [Frozen public documents](pkg/page/MDX.md) against 0.5.0 | All ranges and syntax | First held run 280 of 288 exact with syntax. Fixture correction and repeat 281 of 288, with 2,100 of 2,106 ranges matched. After excluding duplicates and development content, 270 of 277 exact with syntax. After inspecting the seven differences, the regression run matched all 277 files and 2,026 ranges including syntax. All 40 development files matched. |
| MDX editing | 200 alternating pairs on 5 MB of prose, p95 | As fast as Markdown | [Edit cost](pkg/page/MDX.md#edit-cost-on-5-mb-of-prose) at 3bd0718. Replacement and incremental parse took 8,625 ns for MDX and 8,708 for Markdown. The worst offscreen app work p95 was 1.69 ms for MDX, 0.72 for Markdown. Both exceeded 2 ms with GPU wait. Large JSX documents remain unmeasured. |
| MDX display and safety | [Static imports and copy](pkg/page/MDX.md#static-imports-and-copy) | All authored content, no document code runs | **Partly**. At 7eba25c, 6 of 30 development and 15 of 50 held pages met the full content rule. I reviewed 50 first screens in light and dark. The later filename repair passed on five development pages. Generated components and spoken VoiceOver remain open. |
| HTML | [60 README comparisons](pkg/page/MDX.md#readme-comparison) | Preserve structure offline | **Partly**. List container counts differed on 22 files, down from 53. Alignment counts differed on 11, down from 23. Link and image counts still differ. The export proof checked local raster data and blocked active content. |
| Clipboard | [Private pasteboard](pkg/page/MDX.md#clipboard) | Markdown, HTML and RTF | **Partly**. The private board returned all three formats. Textutil dropped HTML list bullets. RTF tables use tabs. No receiving app was opened. |

## What no test here can show

Taste, trust and habit. Pictures side by side, and Jonathan using it every day, decide those. We also start on one platform, so any rival on Windows or Linux beats us there for now.
