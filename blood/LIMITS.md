# How good can it get? The limits, and how to reach them

Jonathan, 2026-12-26: as good as physically and computationally possible, 10 times better than the competition or more, extreme measures welcome.

So the target for each metric is its floor: what the machine itself needs, with nothing of ours in the way. Floors below were measured on this Mac (M4 Pro, 120 Hz display, macOS 27.4, load 9 to 13, C with NEON, 15 to 25 runs, medians). Rival numbers come from iA's own test of 21 apps, published November 24, 2026 (https://ia.net/topics/the-fastest-markdown-editor): an M2 MacBook Air, screen recordings, plus or minus 17 ms. It comes from one of the competitors and ran on another Mac, so it tells us whom to beat, not that we beat them. We rerun everything here before claiming a win.

## Where 10 times is possible, and where it isn't

| Metric | Best rival | Floor here | Our target | Against the best rival |
| --- | --- | --- | --- | --- |
| Open a 4.5 MB file, app running | iA Writer 320 ms (from launch) | read 0.1 ms, find all lines 0.2 ms, then one refresh | next refresh or the one after, 16 ms | about 20 times |
| Cold start to a usable window | iA Writer 250 ms | about 80 ms for an empty Mac app | 120 ms | about 2 times. **10 is impossible**: macOS alone takes 80 |
| Work per keystroke, 5 MB file | not published | tens of microseconds | under 0.5 ms | unknown until measured |
| Key to light | Sublime about 35 ms with a light sensor on an older Mac | 21 ms with normal settings, for a bare window too. About 5 ms reported with display sync off and 2 drawables | under 10 ms | 2 times for sure is not shown yet; up to 5 times if a 240 fps video confirms it |
| Parse Markdown | about 250 MiB/s on one core (parsers' own claims) | memory speed on 14 cores | 5 MB in under 5 ms; one edit under 0.05 ms | about 4 times whole, 100 times or more per edit |
| Find a word in 5 MB | not published | 2.6 ms with the system's search | under 1 ms, on several cores | unknown until measured |
| Typing lost after a crash | seconds, in apps that autosave on a timer | journal write 0.08 ms | nothing after a crash; at most 10 ms of typing after a power cut | a different class |
| Save 5 MB, safe on disk | not published | 7.4 ms with a full flush | under 10 ms, never on the typing thread | at the floor |
| Memory, 5 MB file | not published | 34 to 39 MB for a bare window at rest, about 153 MB while it draws (`spikes/glass`) | under 60 MB at rest | possible. The 285 MB of the page prototype was mostly the driver's peak |
| Frames dropped while scrolling | 0 (iA, Sublime, BBEdit) | 0 | 0, also with tables, math and pictures on screen | a tie at best. Rivals did it with plain source |

A tie at a perfect score is the end of the road for that metric. Then the effort moves to the next one.

## What gets us there

**1. The keystroke.** Our work is already about 2 ms to a drawn frame, so the rest is waiting. Draw at once when the key arrives instead of at the next tick. Test two waiting frames instead of `ui`'s three. Keep the display at 120 Hz for a second after the last key, which is what cured Zed's stutters (https://zed.dev/blog/120fps). Measure with the time the system reports each frame was shown, not with our own clock. No memory allocation on the typing path. `@budget` stops the program when that rule is broken, so tests catch it; the released app doesn't carry the trap.

**2. The document.** A balanced piece tree with line, UTF-16 and block counts in every node, so any position in any file is found in a few steps, also after 100,000 scattered edits. The original is read into memory once and never changed there. It is not mapped: another program may rewrite the file under us, and reading 5 MB costs only 0.1 ms. The prototype's flat lists don't scale to that.

**3. Our own Markdown parser, if `md` is too slow or not exact.** One edit parses only the blocks it touches. The first screen is parsed first; the rest runs on all cores, split at safe places and checked where the pieces meet. Read, Live Preview, outline, find, word count and link check all use this one result, so they can never disagree.

**4. Layout only for what is visible.** Heights below are estimated, corrected in the background and never allowed to move the line you are reading. Shaped lines, math and diagrams are cached by content, so switching mode or theme redraws nothing it doesn't have to.

**5. Opening.** The app stays ready with one hidden, warm window. A cold start does only what the first picture needs: read the file, parse one screen, draw. Fonts, menus, history and spelling come after.

**6. Never lose a word, even when killed.** Every keystroke goes to a small journal beside the save, flushed fully in the background. It also gives undo that survives quitting, and a history of the document, for free. Saving, merging and undo get `verify` models. A test kills the app at every single step of a save, thousands of times.

**7. Proof instead of hope.** Every CommonMark and GitHub example. GitHub's own `cmark-gfm` as the judge in a fuzzer that compares millions of random documents. Incremental parsing must equal a full parse after every random edit. Every speed target becomes a test that fails when we get slower.

**8. Text input and VoiceOver as a real Mac text view.** `ui` drops explicit replacements and cuts long input, which can lose words. Two ways: a thin bridge of our own, or a copy of `ui` in our repo with these fixes (MIT, so allowed). The copy also solves right click, redrawing while a menu is open and the number of waiting frames, but every Blood update then costs us work. Decided after the menu test: the copy. From outside it would take a second text field laid over Blood's and still not reach the draw queue; inside it is about the same number of lines, in the place where the problem is. The price is about 14,600 lines of Mac code to carry along and retest at every Blood update.

**9. Better, not only faster.** Live Preview where nothing jumps when the caret enters a block. Follow a file that an agent is writing at full speed, with every change marked. Tables that stay fast with 100,000 rows. Math and every common diagram type drawn natively. The same page in Read, Live Preview, print and PDF.

## When Blood's own part isn't good enough

Jonathan, 2026-12-26: "if bloods isn't good enough build a better one using blood". So this is decided and needs no new question:

- **Not good enough** means it was measured and misses a target on the scoreboard, gets a result wrong, or can lose text. Not that we would have written it differently.
- **Then we write our own, in Blood,** in `blood/pkg/NAME`, with its own tests and the same test run on Blood's version beside it. Ours replaces theirs only when it wins that test and loses none.
- **Objective-C or Swift** only where macOS offers no other door: text input, menus, VoiceOver, Quick Look. Thin, and counted.
- **The compiler stays as it is,** pinned. We work around its bugs and list them in `BLOOD-PROBLEMS.md`.
- What we copy from Blood's packages keeps its MIT notice.

| Part | Verdict so far | Next |
| --- | --- | --- |
| `ui` editor | failed: 50 ms per key at 5 MB, one style per field | ours |
| `ui` text input | failed: ignored explicit replacements, cut long input | **replaced** in our copy of `ui`. Left to do with the real editor: macOS holds a full second copy of the text (about 2 bytes per letter, and an edit near the start moves the rest). Let it read the document directly instead |
| `ui` window and drawing | menus and right click work through our 130-line bridge. Drawing and timers stop while a right-click menu is open | **decided 2026-12-26: our own copy of `ui`,** pinned at f3fc22cb, in `blood/pkg/ui`, every change kept as a separate small patch. The bridge stays for menus |
| `md` | fast (6.4 to 14.5 ms on one core), but 26 official examples wrong, no places of markers, no parsing of only the changed part | **replaced** by `pkg/markdown`. Left: MDX, `\{` in formulas, frontmatter as a table, the policy for raw HTML |
| `mermaid` | 4 of the old app's 33 types | ours for the missing 29, the common ones first |
| `math.tex` | readable, but it draws with stand-in measurements and a text font | our own drawing with the font's real glyphs and metrics |
| `syntax` | 20 of the old app's 73 languages | **replaced** by `pkg/code`: all 73, 204 MB/s. On held-out real files 95.3% like Shiki for the twenty most used (target 97), 89.1% for the others (target 90). Next round, later: PHP 83, Swift 90, CSS 92, C and C++ 92, Ruby 93, shell 94, SQL 94, then assembly, log, HCL, Julia, HTTP |

## What the compiler itself costs

`blood test` builds every test it picks into one program, so its memory grows with the number of tests. Measured on 2026-12-26 in our workspace (`--engine native --release`, 2 jobs, one after another in the queue, load 14, one run each):

| Tests picked | Peak memory | Time |
| --- | --- | --- |
| 1 of `store` | 0.6 GB | 2 s |
| all 18 of `store` | 0.6 GB | 4 s |
| all 27 of `text`, in its own small workspace | 0.3 GB | 4 s |
| 31 of `ui.doc` | 0.6 GB | 2 s |
| 72 of `ui` | 1.4 GB | 24 s |
| all 1,547, by leaving out the name | 14 GB, then stopped | over 107 s |

Smallest case that shows it: `bloodw test --engine native --release` in any folder of the workspace, without `-k`. Our store code is not involved. So `bloodw` demands a name and sends every test run through the queue, one at a time.

## Experiments, in order, each small and with a number that can fail

1. Time to the glass. Done in part: drawing at once saves 8 ms over waiting for a tick; two waiting frames alone and a held 120 Hz change nothing. Open: film display sync off with two drawables. Fails above 10 ms.
2. Cold start of an almost empty Blood window with one line of text. Fails above 120 ms.
3. Parser core on 5 MB: all lines, all blocks, on one core and on ten. Fails above 20 ms and 5 ms.
4. Piece tree with 100,000 scattered edits. Fails above 0.5 ms per key.
5. Journal: kill at random moments 10,000 times. Fails if one character is missing.
6. Text client: bridge or our own copy of `ui`. Fails if any input case loses or changes a byte.

## What we won't do

Faster by drawing something false: no picture of an old window shown as if it were ready, no text that appears before it is stored, no estimate shown as a fact. No feature from the "Not planned" list. No benchmark tuned to one file: every number runs on prose, tables, code, math, one giant line and CJK.

## From zero

Jonathan, 2026-12-26: "we can boil the ocean and start from zero on anything", and MDX counts as much as Markdown. Next in line, each first as a small experiment that must win on numbers:

1. **Our own drawing without Metal.** One cleared pixel already charges 116 MiB of graphics memory (`pkg/page/NUMBERS.md`), so the scrolling goal of 120 can't be met with Metal. Draw letters, boxes and lines on the processor into two shared surfaces, only what changed. To win: under 80 MiB while scrolling, no frame late at 120 Hz on a large window, the same pixels, and a faster start. If it only wins at rest, use it there and keep Metal for scrolling.
2. **A diagram engine built around one layout.** `pkg/diagram` is ours, but each type routes its own lines and faults get patched one by one. One shared solver for boxes, groups, labels and lines, where "no line through a box, none on top of another, no covered text" are rules and not repairs. Then every one of the 33 types on top of it. To win: no fault on 150 unseen diagrams, and more of them drawn than by the old app.
3. **MDX as a language of its own,** not Markdown with exceptions: components drawn natively, nothing run, nothing hidden.
4. **Math** as a full engine with its own fuzzing against KaTeX, not only the common commands.
