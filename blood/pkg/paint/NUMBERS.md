# Drawing the page on the processor

## Mac second file, 10 MiB typing and view switches (without a window), December 28

Because macOS' screen system crashed at 21:11 on December 28 and windows
could not open until December 29 at 12:35, these paired measurements ran
without a window via `--headless-drive` (CPU renderer) through `timed`,
reversing build order every other pair. Local scripts and full results are
in `pictures/speed-2`.

### Opening a second file (without a window)

40 fresh-process opens per build at each size, comparing `14b685bd`
(`t3/blood-next`) against `t3/blood-speed-2` (skipping the blank loading
frame and menu/toolbar thrash while the worker reads the file). Cells are
median / p95 / max in ms.

| Run | Size | Load | Base | Candidate | Wins |
| --- | ---: | ---: | ---: | ---: | ---: |
| r1 | 10 KiB | 5.36 to 6.94 | 2.337 / 2.834 / 5.145 | 1.199 / 1.527 / 1.591 | 40/40 |
| r2 | 10 KiB | 9.16 to 11.63 | 2.264 / 2.928 / 3.377 | 1.161 / 1.563 / 1.706 | 40/40 |
| r1 | 1 MiB | 5.36 to 6.94 | 2.184 / 2.445 / 2.492 | 1.141 / 1.314 / 2.092 | 40/40 |
| r2 | 1 MiB | 9.16 to 11.63 | 2.122 / 2.747 / 2.950 | 1.094 / 1.475 / 1.523 | 40/40 |

### Typing in Source and `UiEditorBuffer` (without a window)

Decoding UTF-8 directly into the suffix of `UiEditorBuffer` (`gap = 0`)
avoids a temporary full-document `NSString` and removes the 20.97 MB
`memmove` on Key 1 at offset 0 of a 10 MiB note. Across 3 runs x 40 keys
(120 keys/build, without a window):

| Run | Size | Load | Base | Candidate |
| --- | ---: | ---: | ---: | ---: |
| r1 | 10 KiB | 6.94 | 0.234 / 0.338 / 0.882 | 0.232 / 0.323 / 0.993 |
| r2 | 10 KiB | 10.00 | 0.240 / 0.307 / 0.645 | 0.230 / 0.304 / 0.647 |
| r1 | 10 MiB | 6.94 | 0.298 / 0.410 / 2.875 | 0.277 / 0.376 / 0.613 |
| r2 | 10 MiB | 10.00 | 0.312 / 0.432 / 3.152 | 0.294 / 0.367 / 0.577 |

In a 20-pair standalone 10 MiB UTF-8 buffer benchmark (`buf_bench`,
without a window, load 6.64 to 9.78), init fell from `3.412 / 3.927` to
`1.098 / 1.292` ms and first insert at offset 0 fell from `0.624 / 0.930`
to `0.000 / 0.001` ms.

### View switches in a 1 MiB note (without a window)

Comparing `700add64` against `7d77a1a1` across 120 switches per view
(40 each from Read, Live, Side; load 6.64 to 9.78, without a window)
showed no Source-view regression in app code: `mode3` `0.722 / 1.391` vs
`0.719 / 1.491` ms. On `14b685bd` vs `0fede528` (r2, load 6.14 to 8.87,
without a window), Read was `0.655 / 1.037` vs `0.641 / 1.022`, Live
`0.952 / 1.251` vs `0.953 / 1.412`, Side `1.060 / 1.503` vs
`1.035 / 1.452`, Source `0.801 / 1.706` vs `0.786 / 1.603`, and Tab
`0.201 / 0.252` vs `0.207 / 0.281` ms. On first Live Preview in a 1 MiB
note, `store.open` (0.27 to 0.35 ms) and `session.open` (9.75 to 12.07 ms
median, 11.62 to 13.33 ms p95; untouched) account for ~74% of the
headless cost. Deferring `p.page.change` out of Source was tried and
dropped because it shifted 0.21 ms onto Read.

Direct AppKit drawing in `SmModeCell` and redundant-update guards in
`blood/app/native/toolbar.inc` stay committed as unmeasured pending
windowed verification after 12:35. Release bundle size went from
6,283,280 bytes (6,516 KiB) on `14b685bd` to 6,265,456 bytes (6,496 KiB).
All 14 2x pixel outputs matched byte for byte.

## Mac typing and opening, December 28

I alternated packaged releases of 700add64 and 7b352dd6 on the M4 Pro,
reversing the order on each pass. Both used the CPU, generated files,
new profiles and an inactive window. The clock stops after the frame
submission, transaction flush and completion check. It excludes display
latency. The local report and drivers are in
`pictures/speed-1` under the SimpleMD Blood project folder.

### Posted keys

Each size had three pairs of 40 letters in Source at 900 points and 2x.
I kept the December 27 text, zoom and 60 rows, checked every caret and
compared the saved bytes. Load ranged from 4.99 to 5.94.
Each cell is the pooled median / p95 in ms.

| File | Base | Candidate |
| --- | ---: | ---: |
| 1 KiB | 0.765 / 3.220 | 0.594 / 2.432 |
| 10 KiB | 0.784 / 1.472 | 0.689 / 0.932 |
| 1 MiB | 0.887 / 2.924 | 0.704 / 2.496 |
| 10 MiB | 0.947 / 8.458 | 0.787 / 7.031 |

The 10 KiB case met 2 ms. The 10 MiB case missed the previous day's
1.42 ms on both builds. In two traces at that size, fetching a single
event took over 10 ms roughly 2.1 seconds after launch. At 10 KiB
the first key needed a full paint and the second often waited over
6 ms for AppKit. On the candidate the worst 10 MiB key took 16.52 ms,
up from 15.26. Shift selection p95 on 10 KiB rose from 0.967 to 1.631 ms.

I dropped two attempts to save menu searches. Keeping references to menu
items improved 10 KiB p95 from 1.65 to 1.43 ms but hurt 1 KiB and 10 MiB.
Updating two menus when opened won only two of four pairs by median.
Skipping the entire toolbar update when the controls and space are
unchanged won seven of seven pairs against the previous build by median.
Its 10 KiB p95 went from 3.65 to 1.54 ms at load 4.86 to 8.23.
A visible tab strip still gets its full layout.

### Packaged launch on December 29

The current reader missed both goals. Its median was 45.15 ms behind
bare AppKit with existing settings and 60.64 ms behind with fresh
settings. I measured 20 rounds per profile on the M4 Pro at one minute
loads of 4.51 to 8.83. Each cell gives the median and p95 in ms.

| Profile | 2da1cf08 | 08484968 | Bare AppKit |
| --- | ---: | ---: | ---: |
| Existing config | 136.59 / 165.12 | 135.01 / 160.45 | 89.86 / 106.87 |
| Fresh profile | 135.14 / 169.49 | 149.79 / 173.17 | 89.15 / 105.91 |

I reversed the order each round. Both stripped release bundles used
CPU drawing, a private edit folder and a 1,300 byte note that repeats
"The cabin stands beside the lake." Existing profiles had a config
with `autosave=false`. Fresh profiles started without a directory.
Bare AppKit drew one sentence in a borderless window. Every launch
ran through `tools/when-free` with `IDLE_ONLY=1` inside `heavy`.

I sampled the same Mac uptime clock before spawning each process
and after the first successful submission with words, the transaction
flush and the renderer completion check. These inactive windows skip
Finder and activation. The probe can't see physical presentation.

With existing settings the current reader won 10 pairs. With a fresh
profile it won four. Creating and reading the config took 12.35 ms
at the median, up from 0.88. The current build spent another 60.95 ms
starting AppKit and 33.01 creating the window. The first flush took
11.51 ms. Menu updates followed submission in both versions. The
offscreen saving from moving menu work didn't carry over to windows.

I tried reading bundle metadata and preferred languages while the
reader loaded settings. In 20 window pairs per profile at load 5.35
to 7.31, p95 rose from 183.07 to 200.38 ms with existing settings
and from 186.79 to 197.77 with fresh settings. I dropped the change.
The compiler refused a separate attempt to put settings on a worker
because that path calls the Mac service that owns the window and file
watches. I left the service and the settings write alone.

In 20 window pairs at load 8.48 to 12.41, the first literal Find
fell from 1.76 to 0.98 ms at the median and the first pattern from
1.47 to 0.61. A second 5 MB note took 118.09 and 117.49 ms in 20
window pairs at load 7.71 to 12.10. Offscreen, the same open cost
an extra 5.43 ms per pair at load 3.43 to 4.20. The release bundle
grew by 429,328 bytes between revisions. The 10 MiB Replace All
check failed on both releases at the expected zero matches.

### Packaged launch

I started the clock before spawning the packaged executable with a
1,300 byte cabin note. In 30 alternating rounds at load 10.53 to 11.71,
the median / p95 in ms went from 138.23 / 166.17 to 137.82 / 162.94.
Bare AppKit drew one sentence in 91.24 / 105.29. The candidate won
13 of 30 pairs. It missed both 120 and 140 ms. The earlier headless
time to a readable page measures a different path.

In one 138.10 ms candidate launch the shared application took 67.37,
window creation 31.81 and the first transaction flush 12.96 ms.
Reading and parsing took 0.16 and 0.08 ms during AppKit startup.
The menus took 6.12 ms after the first frame. I dropped an early
background Charter lookup. In 24 packaged rounds at load 5.18 to 7.54
it raised p95 from 172.49 to 211.34 ms.

The median opening peak through menu setup was 27.806 MiB before and
27.814 after. At rest after four seconds it was 32.47 and 32.28 MiB
in three pairs at load 8.04 to 10.53. A separate idle interval showed
zero redraws on each. I did not measure energy.

### Open, switch and resize

I sent Command-O with a private panel result, Command and a tab number,
then Command-Option and the four view numbers. Each size had four opens,
40 tab changes and 12 changes into each view. The first switch into Live
includes editor creation. Load ranged from 5.91 to 9.91. Times are
median / p95 in ms. At four or twelve samples p95 is the maximum.

| Action | 10 KiB base | 10 KiB candidate | 1 MiB base | 1 MiB candidate |
| --- | ---: | ---: | ---: | ---: |
| Second file | 24.80 / 51.78 | 17.89 / 19.48 | 25.76 / 54.54 | 19.92 / 28.59 |
| Tab | 29.75 / 31.84 | 1.75 / 3.47 | 29.51 / 31.32 | 1.87 / 2.57 |
| Read | 13.08 / 14.80 | 8.61 / 10.16 | 14.60 / 21.58 | 8.26 / 12.57 |
| Live Preview | 35.26 / 70.04 | 8.52 / 36.46 | 35.27 / 177.67 | 7.96 / 48.96 |
| Side by Side | 34.74 / 36.26 | 8.66 / 10.26 | 35.67 / 42.97 | 9.10 / 14.90 |
| Source | 7.86 / 8.77 | 8.04 / 8.87 | 8.05 / 12.59 | 7.99 / 15.78 |

The candidate dispatches exact shortcut matches to the same menu target
without waiting for a menu flash. Only tab switches stayed under 8.3 ms.
I also stopped blending the transparent center of the reading focus ring.
Giving the mode selector a separate layer helped some 10 KiB cases but
increased Read p95 on 1 MiB from 9.78 to 11.75 ms, so I dropped it.

On 34 sections with local pictures and tables, three passes at 120 Hz
included any wait for the previous frame. Load was 5.15 to 5.70 for
scrolling and 7.88 to 7.96 for resizing. Values are median / p95 / max in ms.

| Action | Base | Candidate | Over 8.3 ms before / after |
| --- | ---: | ---: | ---: |
| 1,074 wheel steps | 2.49 / 2.98 / 18.96 | 2.44 / 2.90 / 13.57 | 4 / 3 |
| 360 indicator drags | 2.60 / 3.37 / 4.61 | 2.62 / 3.45 / 6.53 | 0 / 0 |
| 360 resizes | 7.73 / 11.89 / 15.27 | 4.03 / 6.38 / 16.79 | 119 / 7 |

The window draws an already queued live resize before polling for more
events. The wheel moved the page 42 points at a time to the last partial
step. Neither indicator reversed on the candidate, down from 16 reversals
per pass. End now fills the view backward from the last visible block
when estimates for pictures or tables fall short.

After timing, bddb5e7f made the toolbar classes and callback private
to the Mac binary. The release package fell from 6,614,727 bytes on
700add64 to 6,614,439. Both instrumented candidates had identical
machine instructions. The foreground guard declined the timing repeat
twice. In the final headless run, 14 pairs matched the original 2x
pixels. Only the two indicator strips changed in the scroll comparison.

## Mac drawing, December 27

The Mac document app now draws on the CPU by default. Set
`SIMPLEMD_BLOOD_DRAW=metal` to use Metal for the whole app.
Other clients of the shared window code still use Metal.

### What changed

The scroll code treated every photograph as new ink. It now reuses
the overlapping rows when the photo moved by a whole number of pixels.
The source, tint, scale, corners and visible crop must still agree.
The small C test failed on the old comparison. It also checks that
changing the crop or the tint forces a redraw. The CPU surface now
carries the same sRGB profile as the Metal layer. Core Graphics converts
the Display P3 input to sRGB before either renderer sees it.

The one-pixel Metal control went from 0.67 MiB of graphics memory
after encoding to 115.66 MiB after the first clear. The texture and
other live Metal resources still totalled 0.91 MiB. A copy raised the
charge to 211.73 MiB. After 2.2 seconds idle it fell to 3.13 MiB.
This run had no window or drawables. I ran it once on the M4 Pro at
load 8.65. The driver accounts for most of the peak even at one pixel.

A color glyph used to trigger that second copy. On unified memory
the compact color texture now starts with empty gutters and takes
direct writes while every frame slot is idle. Busy frames still use
the queue. The initial text texture uses 256 rows instead of 512.
In a separate three-pair launch trial at load 10.02 using
`spikes/page/sample.md` with a moon emoji, Metal's median peak fell
from 248.69 to 163.52 MiB. This was before the final surface metadata
and row changes. On both paths, Latin, CJK and emoji text matched
fresh renders after the textures grew.

### Size

I rebuilt the December 26 comparison commit, 709b6f1c. Its stripped
executable was 3,867,220 bytes. The starting
commit 495e7581 was 5,755,024. Machine code grew by 1,603,192 bytes,
C strings by 106,824, constants by 54,848 and Blood's trap locations
by 43,127. These are sections of the executable. The source changes
included typing commands, the app driver, tabs, diagrams, page layout
and native controls. Source line counts cannot tell us how many
executable bytes each feature added.

Using the compiler's size setting, `--opt s`, reduced the packaged
app from 5,758,393 to 4,919,241 bytes, counting all files once.
I built both with `app/build-app`. The release executable now takes
4,915,872 bytes. The package still includes both renderers, commands
and the window driver. Both bundles lack Finder extensions. I checked
the final bundle signature. Rendering `app/proof/first.md` in light
and dark at 780 by 680 points, 2x, changed no color by more than one
level. The historical build, starting build and final build started at loads of
9.88, 16.22 and 10.57. I compared the resulting files.

The app is built for speed after all. In 12 alternating headless renders of each build
at load 6, the size setting changed nothing on a small note, but on 5 MB it took
31.1 ms to parse instead of 28.1 and 21.8 ms to survey instead of 19.6. That is
0.84 MB against a tenth of the work on every large note.

### Long use

One offscreen release process used the CPU path and generated notes,
each with 100 headings. I warmed it with the same 30 notes, a round
of 2,000 switches and 500 opens and closes. I then repeated the round
and scrolled the first note for 600 seconds without pacing. The app
submitted all 821,224 requested scroll frames. The process footprint
was 36.02 MiB after warmup, 37.66 after switching, 37.80 after opening
and closing, and 29.72 at the end. After the first 10 seconds of
scrolling the live allocation count stayed between 25,317 and 25,333.
The second batch of opens still added
about 150 KB of live allocations in that sample. I couldn't attribute
those to an owner.

This was the size-optimized drawing trial before the display link,
surface profile, photo band and offscreen row changes. Load started at 9.58
and reached 35.98 during other jobs. This tests retention under load.
I excluded the run from speed comparisons. It doesn't test AppKit
windows or the compositor.

### Large pictures

I rendered a translucent Display P3 gradient with code, a table and a
Mermaid diagram. All 24 CPU and Metal pairs were within two levels per
8-bit channel. That included light and dark, 1x and 2x, split pages and
zoom. The offscreen proof used 5120 by 2880 and 6016 by 3384 pixels.
I also compared the light and dark split pictures by eye. The scale
and full screen tests used delegate callbacks. I didn't change displays.

The starting CPU path lost on big pictures. Even after I reused
translated photos, the CPU completed 273 frames at 5K and 245 at 6K
in the same two-second test at load 6.25 to 6.47. Offscreen drawing moved
every row in memory at every step and a single worker could get the
whole strip of new pixels. I now keep a row offset as the window does
and copy in order on readback. Large photos get 64-row bands.

Each cell counts completed offscreen frames in one two-second run.
The driver scrolled 180 points at a time and reversed every 40 steps.
It checked the selected document and the number of submissions. I ran
the starting version at load 6.30 to 6.98 and the new one at 7.15 to 9.60.

| Frame | Starting CPU | Starting Metal | New CPU | New Metal |
| --- | ---: | ---: | ---: | ---: |
| 5K | 182 | 363 | 800 | 342 |
| 6K | 153 | 253 | 755 | 264 |

At 6K the CPU spent 7.96 processor ms per frame against 2.61 for Metal.
These are aggregate CPU times. I didn't measure energy or screen refresh.

The separate 100-tab case showed every tab with a picture and switched back and forth.
Footprint after the last switch was 171.25 MiB on the CPU and 544.27 on
Metal. This is a heavier workload than the ten-note test.

A 120-step inactive resize trial at starting load 9.62 took 9.36 ms
at p95 on CPU and 75.86 ms on Metal. These include accumulated lateness.
CPU missed 18 scheduled starts through completion and Metal missed 119.
The trial predates the final profile and row changes.

### Opening a note

I ran 20 alternating rounds of four packaged release builds with a fresh
profile and a 1,300-byte generated note per process. The one-minute load
ranged from 8.95 to 11.87. The clock starts before spawning the program.
I passed the file on the command line. An inactive
window driver checked that the reader had words, the page submission
succeeded and the Metal fence finished. It kept the app behind other
windows. This excludes Finder, activation and display latency.

| Build | Median ms | p95 ms | Median peak through first menu update, MiB |
| --- | ---: | ---: | ---: |
| Starting Metal | 131.55 | 146.67 | 152.49 |
| Starting CPU | 136.38 | 155.58 | 30.19 |
| New CPU | 139.07 | 161.27 | 29.99 |
| New Metal | 125.41 | 137.57 | 151.92 |

The new default took 7.52 ms longer at the median than the old default.
Both missed 120 ms. For windows that stay still I deferred display refresh
callbacks until the first request for them. I checked the first request
and the pause that follows. The time after window creation through view
attachment fell from 4.25 to 1.69 ms on CPU and 8.08 to 1.89 ms on Metal.
The first draw and AppKit startup varied more than that.

| Stage in ms | Starting Metal median / p95 | New CPU median / p95 |
| --- | ---: | ---: |
| Spawn through reader entry | 8.22 / 9.82 | 7.85 / 9.35 |
| Settings | 0.77 / 1.10 | 0.72 / 0.99 |
| Theme and font metrics | 3.75 / 4.69 | 3.77 / 4.06 |
| Shared application | 62.28 / 71.03 | 67.48 / 84.40 |
| Finish launching | 1.42 / 5.06 | 1.51 / 5.42 |
| Window | 23.06 / 26.97 | 30.26 / 33.86 |
| Sidebar restore | 0.006 / 0.007 | 0.006 / 0.007 |
| Layout | 0.92 / 1.05 | 0.90 / 1.00 |
| Draw through submission | 13.38 / 18.01 | 13.64 / 16.51 |
| Menu construction | 5.93 / 24.25 | 5.92 / 8.09 |
| Recents | 0.048 / 0.052 | 0.046 / 0.055 |

The menu and recents stages ran after drawing. Each row has its own
median. The peaks are early samples. The guard declined the separate
four-second rest proof twice.

### Posted keys on December 27

I posted 40 letters at the start of each file in three alternating
pairs per size. I kept every key, including the first. The time ends
after submission, the CPU transaction flush and return from the app
loop. This excludes physical display latency. The proof checked each
selection, 40 moves and 40 Shift selections, then compared the bytes.
Load was 7.57 to 9.28.

| File | Starting CPU median / p95 ms | Trial CPU median / p95 ms | Median through renderer entry, before / after |
| --- | ---: | ---: | ---: |
| 10 KiB | 0.745 / 2.361 | 0.720 / 2.127 | 0.504 / 0.483 |
| 10 MiB | 0.758 / 2.003 | 0.760 / 1.421 | 0.519 / 0.517 |

The smaller note still missed 2 ms. These timings include the toolbar
and display link changes. They precede the last surface profile, photo
band and offscreen row changes. The Mac stayed in use on two attempts
to repeat the comparison on the final build.

The old script asked for 50% zoom. The app now stops at 70%, which
put the requested 60 lines beyond the screen. I kept the line count,
set the writing size to 13 and line height to 1.72 and used 900 points
at 2x. I also corrected the Shift injection. The previous search matched
an unrelated key event after the driver gained another input path.

The early keys account for much of the variation. With phase logging
at load 6.73, the first 10 KiB key needed a fresh buffer, a full draw
and a flush. The second spent 5.98 of 6.67 ms in event delivery and
polling. On the fifth, AppKit processed another event before the key
and the app submitted an extra unchanged frame. Avoiding redundant
toolbar assignments removed the repeated writes to the selected segment.
It didn't eliminate those AppKit delays.

The 10 MiB case repeats a sentence and a newline without a blank line.
The starting branch already has the plain paragraph edit path in
`pkg/markdown/words.blood`. It updates the length of the edited text token
and keeps the other tokens. I couldn't reproduce the historical 15 ms
before rendering and made no parser change.

### Repeating the comparison

Run from `blood` on an Apple Silicon Mac. Build the probes one at a
time because each uses the same compiler folder. The option
`TRIAL_BASE` restores the starting Mac and Blood drawing sources
in the disposable build.

```sh
slot() {
    gb=$1
    seconds=$2
    shift 2
    ~/.local/bin/mac-slot run --project Simple-md-Blood --gb "$gb" --limit "$seconds" -- "$@"
}
export WAIT=0 BLOOD_JOBS=2
slot 5 150 env TRIAL=Before TRIAL_BASE=495e7581 python3 -B pkg/paint/trial.py
cp build/keys build/Before-keys
slot 5 150 env TRIAL=Final KEY_OPT=s python3 -B pkg/paint/trial.py
cp build/keys build/Final-keys
bin="$PWD/build/Final-keys"
slot 1 30 python3 -B pkg/paint/path.py "$bin"
slot 1 30 python3 -B pkg/paint/surface.py
slot 1 30 sh -ec 'clang -std=c17 -Wall -Werror pkg/paint/scroll.c -o build/scroll && build/scroll'
slot 2 115 python3 -B pkg/paint/panels.py "$bin"
slot 2 90 python3 -B pkg/paint/stress.py "$bin"
slot 2 90 env SMD_CHECK_PAINT=1 python3 -B pkg/paint/stress.py "$bin"
slot 1 660 env REPEAT=2 python3 -B pkg/paint/distance.py "$bin" 600 500
slot 1 120 env STARTS="Before-metal Final-default Before-cpu Final-metal" PAIRS=20 tools/proofs "$PWD/build" ../../pkg/paint/launch.py
slot 1 45 env NOTE=moon STARTS="Before-metal Final-metal" PAIRS=3 tools/proofs "$PWD/build" ../../pkg/paint/launch.py
slot 1 45 env SIMPLEMD_BLOOD_DRAW=cpu tools/proofs "$bin" ../../pkg/paint/controls.py
slot 1 45 env KEY_DEBUG=1 CASE=geometry tools/proofs "$bin" life.py
slot 1 45 env CASE=resize RESIZE_DRAW=cpu tools/proofs "$bin" life.py
slot 1 45 env CASE=resize RESIZE_DRAW=metal tools/proofs "$bin" life.py
slot 1 150 env PAIRS=3 python3 -B pkg/paint/keys-paired.py Before Final
slot 1 30 sh -ec 'clang -O2 -Wall -Werror -fobjc-arc -framework Metal -framework Foundation app/proof/metal_cost.m -o build/metal_cost && build/metal_cost'
slot 5 150 app/build-app
./bloodw check
./bloodw test -k 'paint.'
```

The results below predate the change of default.

## Posted keys and frame completion

I tested c881a4e and a change to the CPU scroll estimate on the M4 Pro.
For each sampled glyph the estimator checks the same position from both
ends of the old command list. An exact match fixes the distance at zero.
Other glyphs still use the column search. The renderer still compares all
commands before it decides which pixels to keep.

The probe posts a key to the inactive window, polls AppKit and serves the
desk until the expected selection and a submission both arrive. Timing
starts before constructing the event. It includes editing, layout, drawing
and return from the app loop. CPU includes the Core Animation flush.
Metal also waits for the command buffer fence. Neither includes the delay
before the display shows the frame. The Metal wait uses a polling loop,
which counts toward process CPU time.

Each run inserts 40 letters at the start of a generated file. It then
alternates left and right 40 times and repeats with Shift. It checks every
selection and the saved bytes. It allows at least 16.67 ms between keys.
No warmup samples were removed. The source view fits 60 complete lines at
50% zoom. The wide case uses the full screen delegate callbacks and a
1728 point width. It does not switch Spaces. Both cases use 2x and light
appearance. I reversed renderer order between widths and file sizes.

Each pair of times gives median/p95 in ms. Load gives the one minute
average before and after the change, sampled at the end of each run.
The last column gives median time through renderer entry after the change.
Each file repeats a sentence with a line break and no blank lines.

| Bytes | Width | Draw | Load | Type before | Type after | Move after | Shift after | Before draw |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10240 | 900 | cpu | 7.57/7.99 | 0.59/2.56 | 0.58/2.67 | 0.41/0.53 | 0.37/0.64 | 0.34 |
| 10240 | 900 | metal | 7.13/8.15 | 1.80/7.25 | 1.92/5.33 | 1.57/3.35 | 1.69/2.33 | 0.36 |
| 10240 | 1728 | metal | 7.13/8.15 | 2.44/9.23 | 2.58/8.60 | 2.24/4.93 | 2.08/3.67 | 0.35 |
| 10240 | 1728 | cpu | 7.04/9.50 | 0.59/3.20 | 0.62/3.49 | 0.36/1.34 | 0.36/0.54 | 0.35 |
| 10485760 | 900 | metal | 8.79/9.30 | 17.67/19.12 | 16.52/19.96 | 1.57/8.10 | 1.63/2.44 | 15.18 |
| 10485760 | 900 | cpu | 8.79/8.87 | 15.98/18.59 | 15.35/20.90 | 0.35/0.50 | 0.33/0.54 | 15.13 |
| 10485760 | 1728 | cpu | 9.05/8.80 | 16.40/18.90 | 15.34/16.18 | 0.36/1.15 | 0.37/0.72 | 15.12 |
| 10485760 | 1728 | metal | 9.13/8.80 | 19.15/25.07 | 18.08/24.65 | 3.82/7.53 | 3.03/6.32 | 15.00 |

The change gave no consistent end to end typing improvement. A separate
C comparison of changes on 1,920 glyphs with a single insertion at the
front took 65.66 microseconds before and 11.62 after at the median of
five batches of 1,000 calls per version, load 7.16. That comparison
excludes the rest of the frame.

A blank line every eight lines cut median time before drawing on the
900 point 10 MiB CPU run from 15.13 to 0.33 ms. This isolates a
document shape effect but does not identify the function responsible.

### Short paragraphs

These runs use the same keys at 900 points, then switch to Read and
scroll 42 points per step, reversing every 20 steps. The clock starts
at the scheduled time, so a late start counts against the 8.33 ms budget.
Each run has 120 steps. Memory is process footprint after scrolling.
The last column gives process CPU seconds per minute for typing, scrolling
and rest, extrapolated from the short samples. Rest uses the second of two
1.1 second intervals. These rates include the driver and exclude WindowServer.
The 1x callback is simulated. Resize initially reset it to the display scale.
I discarded those runs and checked the scale on submission in the repeat.

| Bytes | Scale and theme | Draw | Load | Type | Move p95 | Shift p95 | Scroll | Late | MiB | CPU s/min |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10485760 | 2x light | cpu | 7.98 | 0.55/2.54 | 1.67 | 1.75 | 1.59/3.29 | 0 | 160.1 | 4.49/7.55/0.015 |
| 10485760 | 2x light | metal | 7.76 | 2.93/10.33 | 6.98 | 6.06 | 4.62/7.25 | 1 | 283.6 | 13.72/16.62/0.013 |
| 10240 | 2x dark | cpu | 6.84 | 0.57/3.82 | 0.55 | 0.56 | 1.65/1.78 | 0 | 59.6 | 4.53/5.92/0.018 |
| 10240 | 2x dark | metal | 6.87 | 2.32/8.33 | 4.27 | 4.52 | 3.81/6.23 | 0 | 181.8 | 10.09/19.06/0.022 |
| 10240 | 2x light | cpu | 7.68 | 0.56/2.79 | 0.51 | 0.51 | 1.65/1.82 | 0 | 60.8 | 4.53/6.26/0.023 |
| 10240 | 2x light | metal | 7.48 | 1.90/7.75 | 4.54 | 3.71 | 5.84/7.88 | 3 | 183.2 | 8.90/27.65/0.023 |
| 10240 | 1x light | cpu | 5.42 | 0.55/2.22 | 0.44 | 0.57 | 1.41/1.53 | 0 | 35.1 | 3.54/4.11/0.127 |
| 10240 | 1x light | metal | 5.63 | 1.30/3.92 | 1.53 | 1.78 | 2.94/3.03 | 0 | 156.9 | 5.46/8.64/0.023 |
| 10240 | 1x dark | cpu | 5.38 | 0.52/3.59 | 0.48 | 0.41 | 1.38/1.49 | 0 | 34.0 | 3.21/3.82/0.018 |
| 10240 | 1x dark | metal | 5.11 | 1.32/4.69 | 1.54 | 1.80 | 2.80/3.10 | 0 | 155.9 | 5.72/7.77/0.019 |

Run from blood. The probe writes build/keys.txt. Groups 0 through 3
cover typing, moving, selecting and scrolling. The three timing pairs
give submission, completion and renderer entry. The final fields give
CPU seconds per minute and footprint in MiB. Scroll adds misses and idle
CPU seconds per minute.

```sh
tools/when-free true && WAIT=0 ~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 110 -- python3 -B pkg/paint/keys.py
tools/when-free true && WAIT=0 ~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 150 -- env KEY_PARAGRAPHS=1 KEY_SCROLL=1 KEY_SCALE=1x KEY_THEME=dark python3 -B pkg/paint/keys.py
```

### Other checks

In a separate 2x CPU run with KEY_DEBUG=1 and SMD_CHECK_PAINT=1,
the first 40 keys produced 41 draws. Two painted all 3,020,400 pixels.
The other 39 painted at most 22,707 pixels each. The second full draw
came with a second submission during key five. The pool needs a complete
image for a new backing buffer. This test does not measure compositor
traffic or prove one line of damage for every key.

The baseline resize proof at load 7.97 to 8.21 missed 0 of 360 deadlines
on CPU and 209 on Metal. The worst CPU step took 6.96 ms, including
3.54 ms in setFrame. The worst Metal step took 47.04 ms. It started
35.15 ms late and spent 8.52 ms in the renderer and 2.15 ms after
submission. These sweeps change dimensions every step, so they skip
the same size motion estimate. A repeat with the change at load 6.83
to 6.99 missed zero of 360 on both paths. CPU p95 ranged from 3.01 to
5.28 ms and Metal from 6.25 to 7.70 ms. The worst CPU step spent 5.77
of 8.14 ms in AppKit polling. Load differed and the change cannot explain
the Metal result. I did not get a matched run at load 12.

Ten alternating starts at load 5.09 to 5.48 gave medians of 92.84 ms
for bare AppKit, 152.80 for CPU and 137.31 for Metal. Metal beat CPU
nine times. The ten tab proof at load 5.30 to 5.33 used 270 switches per
renderer. CPU took 3.05/6.32 ms and 54.30 MiB at rest. Metal took
5.26/8.73 ms and 64.67 MiB. At 100 tabs CPU used 75.69 MiB.
The last Metal launch had no log when the nested proof stopped. A separate
retry gave 85.28 MiB. The commands were the tab round commands
below with START_COUNT=10 and STARTS="floor probe metal". These runs
used the default appearance and actual screen scale.

At load 9.14 the pictures command below matched all 20,000 generated
frames to full draws. Across 80 headless CPU and Metal pairs, the largest
channel difference was one. Neither that check nor the scale and full
screen callbacks establish physical display behavior. Sleep and wake on
hardware, Spaces, mixed scale displays, display profiles, wide gamut
images, screen recording, sharing and reduced transparency still need
manual checks. The CPU life.py sleep and geometry cases passed with injected
notifications and callbacks. Metal remains the default.

Both paths passed the 26 default proofs plus tabs.py, commands.py and
open_policy.py. The first Metal window proof still showed byte 804
after the external prepend instead of 812. It passed on retry. The log
does not show whether the watch or the reload missed the sample.
Both paths passed atlases.py. The app links and config files passed
9 tests, paint passed 3. UI passed 1,176 of 1,197 after the Mac shell
retest. Five Mac probes had failed to compile with -Wshadow because
the Metal readback locals hid the CPU dimensions. Renaming those locals
fixed the builds and left the release executable byte identical.
The 21 remaining failures cover missing platform sources, shader scripts,
headers and example files. Check and lint exited successfully. UI lint
gave 102 advisories. Tracked .m, .h and .inc files in pkg/ui/mac and
app/native grew from 24,881 lines to 24,886.

## Incremental drawing

The renderer keeps the commands that produced each buffer. It estimates
vertical movement by matching glyphs in the same column, then checks the
commands in order. It marks cells in a 64 by 64 grid for unmatched old
and new ink. The same comparison covers the exposed strip, fixed bars,
scrollbar, selection, caret and sticky headings. It combines adjacent
cells into disjoint rectangles. Above half the page it draws everything.
A matching frame needs no new buffer, draw or presentation.

Each window layer owns up to three IOSurfaces. A buffer can wrap at
any row. Two layers display the parts of the same buffer above and below
that row. The alternate measurement moves rows in memory. Offscreen
exports always keep the rows contiguous. A hidden window gives up its buffers.
The next window can borrow a recent image for one second. A new scale or a reused
atlas invalidates the old commands. Releasing an image frees its slot
and compacts the image bytes. The glyph shelves, overflow area and symbol
cache have fixed limits. Blood paints fewer than 1.5 million changed
pixels on one thread. Larger jobs split the rows between workers.

The Mac adapter has 314 lines in pkg/ui/mac/paint.inc, 64 in
paint_cache.inc and 147 in damage.h. The test parent alone links
IOReport. Its GPU Energy channel counts the whole Mac. The parent
also samples WindowServer CPU time with ps because proc_pid_rusage on
WindowServer returned EPERM. Neither reading identifies this app's share.
The process energy counter and Metal command buffer times stay separate.

## Tabs in one window

Each window polls one host. Its selected pane owns the frame and
accessibility tree. Switching moves those buffers to the next pane.
The old pane keeps its document, edits, selection and scroll position.
Hidden readers outside the last ten selections release their shaped lines.
An inactive editor keeps its UTF-16 mirror for incoming edits. One AppKit
text view serves the window. It finishes composition before detaching
the old callback.

### What the proofs exercise

Run `tools/proofs "$APP" tabs.py picker window zen` in the Mac queue.
The driver sends events to its own inactive windows and checks the selected
tab, represented URL and edited flag. It never changes system preferences.

| Behavior | Proof in app/proof |
| --- | --- |
| Command-T and the plus button | tabs.py opens an empty tab both ways and checks the count. |
| Command-W | tabs.py checks that the window keeps its other documents. picker checks pinned tabs. |
| Shift-Command-T | tabs.py reopens third.md and checks its path. |
| Control-Tab and Shift-Control-Tab | tabs.py sends both key events through the desk. |
| Shift-Command-[ and Shift-Command-] | tabs.py posts the shifted braces through AppKit. |
| Command-1 through Command-9 | tabs.py checks each path in twelve tabs. Command-9 chooses the last. |
| Move Tab to New Window | tabs.py checks two windows and the moved document. |
| Merge All Windows | tabs.py checks one window, the count and selected file. |
| Window menu | tabs.py rebuilds the menu and selects third.md. |
| Prefer tabs | tabs.py injects Manual and Always for Finder opens. The full screen branch needs a manual check. |
| Restart | tabs.py launches again with the same private profile and checks the selected file. Restored files can be edited at once. |
| Open Recent | window and tabs.py open a named recent file. |
| Open twice | tabs.py opens the same path again and checks the count. |
| Pointer and keyboard | tabs.py drags within a bar and between windows, tears off a tab, scrolls and closes with hover and middle click. Move Tab Left and Right are in the Window menu. |
| Appearance | tabs.py checks the selection in eight themes. zen hides and restores the strip. The bar uses no animations. |
| Accessibility | tabs.py checks the group role, tab subroles, distinct names, selected state, press and custom close actions. |
| Input methods | tabs.py marks Japanese text, switches, types in the second tab and checks both buffers and saved files. |
| Hidden disk conflict | tabs.py replaces the file while its tab is hidden. It checks both the retained draft and the outside bytes. |

These checks cannot establish physical presentation, spoken VoiceOver
output, input through a real candidate window or the feel of a drag.

### One window compared with native tabs

On the M4 Pro at 69e2145, each generated file began with its own heading
followed by `spikes/page/sample.md`. The driver checked the selected ID,
represented path and a submission with words after every open. It visited
each of the 90 ordered pairs three times. It sampled task footprint after
2.2 seconds at rest, then every ten switches. The 100-file run showed and
submitted every document before the rest interval. No timing measures
the physical display.

| Renderer | Load for 10 / 100 | 10 at rest MiB | 100 at rest MiB | 10 peak sample MiB | Submit median / p95 ms | Fence p95 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| CPU | 21.16 / 20.49 | 53.77 | 76.11 | 90.77 | 3.53 / 9.10 | 9.10 |
| Metal | 21.23 / 20.13 | 64.24 | 85.19 | 201.61 | 4.85 / 9.22 | 9.63 |
| CPU repeat | 7.44 / 7.30 | 54.61 | 75.55 | 80.52 | 2.37 / 3.84 | 3.84 |
| Metal repeat | 7.33 / 7.68 | 75.91 | 84.81 | 200.88 | 4.50 / 5.67 | 6.69 |

Both renderers met the rest limits of 80 and 120 MiB. Only the CPU
repeat met 4 ms at p95. Selection p95 in the repeat was 0.93 ms for
CPU and 0.92 ms for Metal. In the first run, selection alone, including
window metadata, took 0.89 ms
at the median and 6.23 at p95 on CPU. On Metal it took 1.01 and 5.17.
The [native tab comparison](#ten-native-tabs) includes the Metal fence
and ran under a lighter load.

The shell could allocate a second full-size overlay when the bar appeared. The shell now keeps the bar above the page and its
footer without an overlay drawable. The first 100-tab test timed out
during open 71. The driver now waits for a completed page on every open
without waiting for prefetch to go quiet between documents.

### Resize and startup with the tab bar

Three sweeps per renderer requested 120 sizes each at 120 Hz, with
60 paragraphs of generated text. Load ranged from 18.18 to 20.13.
CPU missed 17, 30 and 9 deadlines. The p95 values were 10.39, 10.97
and 10.04 ms. Metal missed 114, 57 and 106 through its fence. Its
p95 values were 66.05, 15.22 and 51.52 ms. A late request counts
the time it spent waiting for a previous request.

The worst CPU step took 18.41 ms. It began 0.68 ms late and spent
1.08 ms in the resize call. The next 15.32 ms passed before entering
the renderer. Command preparation took 0.02 ms, buffer acquisition
0.26, painting 0.88, layer changes 0.13 and the explicit transaction
flush through renderer return 0.002. The pool acquires one writable
buffer at a time.

A second pass at load 12.07 separated the AppKit poll from page work.
The CPU sweep finished all 120 steps in budget. Its p95 was 3.21 ms
and the maximum was 3.66 ms. The poll took 0.69 ms at p95, desk
and layout 0.034, buffer acquisition 0.23 and painting 0.98. Metal
missed 52 deadlines with a p95 of 13.82 ms. The next nested window
proof stopped while T3 Code was in front. No third log appeared.
The repeat covers one sweep per renderer. It cannot isolate the cause
of the earlier slow poll or layout steps.

Ten starts per variant alternated order at load 16.79 to 18.55.
The reader opened `spikes/page/sample.md`. The test bundles used
private identifiers, no Finder extensions and the reader's Info.plist,
with document types removed only in the first bundle control.
The menus and titled variants each change one thing in the typed floor.
The floor draws a sentence. All rows use the same inactive launch
policy. Each cell gives a separate median in milliseconds.

| Variant | Spawn through readable | Shared application | Window creation |
| --- | ---: | ---: | ---: |
| Bare AppKit | 121.80 | 79.36 | 23.23 |
| With PDFKit, CoreText and ImageIO links | 121.73 | 73.01 | 25.17 |
| Bundle without document types | 129.83 | 89.57 | 23.00 |
| Bundle with document types | 139.74 | 96.77 | 23.06 |
| With a File menu before launch | 171.65 | 97.64 | 29.75 |
| With title and window controls | 168.83 | 92.04 | 47.07 |
| CPU executable | 169.07 | 62.54 | 40.04 |
| CPU bundle | 205.82 | 81.86 | 45.76 |
| Metal executable | 175.33 | 67.08 | 32.81 |

The CPU executable missed the 20 ms gap to bare AppKit. The CPU
bundle also missed against the titled bundle. CPU submission took
29.65 ms, including 12.45 in preparation, 1.29 drawing and 15.95
from before the flush to renderer return. Menu construction already
follows the first submission. The spread of the samples limits what
we can attribute to the frameworks and document types.

At load 7.68 to 8.69, twelve more starts per executable gave medians
of 98.46 ms for bare AppKit, 158.19 for CPU and 160.85 for Metal.
The existing trial that prepares Charter masks and a 2x buffer while
AppKit starts took 158.17 ms. It won eight of twelve pairs, saving
6.78 ms at the paired median. Even this trial missed the startup goal.
It remains confined to the probe.

### Recovery and checks

At load 25.55, 25.48, 21.49, the CPU headless driver passed four
50,000-step sequences. Each step selected its document before sending
input. The runs included 324 disk changes and 168 closes and reopens.
The tests also detached and rejoined tabs. The CPU kill run at load
9.29, 9.60, 10.52 verified all three documents after each of 1,000
process kills across 15,652 acknowledgements. It stopped 100 times
after the old pane lost selection, 100 times just after changing the
host and 800 times at random. These are headless transitions through
the same desk code. They do not test power loss.

Session passed 24 of 24 and the combined links and config selection
passed 15 of 15. Neither refused a test. The slab, accessibility and
Mac smoke selection passed 152 of 153 with zero refusals. The iOS
link test at `pkg/ui/mac_smoke_tests.blood:133` invokes Clang on
`pkg/ui/ios/BloodViewController.m`. The checkout at d357040 and
the candidate both contain only surface.blood in that directory.
The standalone shader check returned early because Xcode reported a
missing Metal Toolchain. The native Metal smoke passed.

The app, UI and paint passed check. App and paint passed lint.
Clang with C23, ARC, Wall, Wextra and Werror first found unused
parameters on the weak raster fallback. The changed translation
units passed after the fix. The first window driver sent text to the
background view. Using the shell's editor view fixed the crash and
the editor, picker and context menu failures. Counting every AppKit
window after merging also failed. The test now checks the live host
for each window. Both renderers passed tabs.py and all 26 default proofs
on the corrected build. The foreground guard deferred seven CPU proofs.
They passed separately, as did open_policy.py and commands.py on CPU.
The CPU and Metal queue jobs began at one-minute loads of 9.19 and
9.63 respectively. The CPU retry began at 19.13.

The changed Mac sources in app/native and pkg/ui/mac totalled 7,751
lines at d357040 and 8,171 after the change. This includes 86 lines
of tab driver code. The separate native floor and life probes grew
from 110 to 123 lines. Counts use wc -l.

### Reproduce the tab round

Run each command in the Mac queue from `blood`. Use the release
executable built by `app/alone` for APP. The life probe records an
extra timestamp after the AppKit poll starting at 856a546.

```sh
READER_PAINT=prepare python3 -B app/proof/measure.py
tools/proofs "$PWD/build/measure" tab_pairs.py
START_COUNT=10 STARTS="floor linked bundle typed menus titled probe reader metal" tools/proofs "$PWD/build/measure" starts.py
START_COUNT=12 STARTS="floor probe warm metal" tools/proofs "$PWD/build/measure" starts.py
python3 -B app/proof/editor_measure.py life
tools/proofs "$PWD/build/life" resize.py
for mode in cpu metal; do
    SIMPLEMD_BLOOD_DRAW=$mode tools/proofs "$APP" tabs.py
    SIMPLEMD_BLOOD_DRAW=$mode tools/proofs "$APP"
done
SIMPLEMD_BLOOD_DRAW=cpu tools/proofs "$APP" open_policy.py commands.py
SIMPLEMD_BLOOD_DRAW=cpu python3 -B app/proof/editor_measure.py mixed 50000 28013 28151 28277 29021
SIMPLEMD_BLOOD_DRAW=cpu python3 -B app/proof/editor_measure.py kills 1000 39043
pkg/session/alone test -k session. --engine native --release --timeout 150
app/alone test -k links -k config --engine native --release --timeout 150
DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer ./bloodw test pkg/ui/slab_tests.blood pkg/ui/slab_layout_tests.blood pkg/ui/slab_motion_tests.blood pkg/ui/a11y_tests.blood pkg/ui/mac_smoke_tests.blood --engine native --release --timeout 150
```

## Third round

Metal is still the default. The document app chooses in
`ui_cpu_documents`. The explicit choices are `SIMPLEMD_BLOOD_DRAW=cpu` and
`SIMPLEMD_BLOOD_DRAW=metal`. The Mac files now have 419 lines in paint.inc,
67 in paint_cache.inc, 7,321 in metal_mac.m, 6,802 in shell_mac.m,
160 in ui_abi.h and 763 in app/native/app.m. The timing helper has 33.

### Launch and the AppKit floor

On the M4 Pro I used 40 runs per column, reversing the order on each
pass. One-minute load ranged from 4.98 to 6.44. The parent sampled
mach_absolute_time before spawn. The reader opened spikes/page/sample.md.
The floor used a 900 by 820 point borderless window, a filled CATextLayer
and one sentence. It used the same inactive policy as the reader. The CPU
clock ends at submission and transaction flush. Metal includes its command
buffer fence. No test waits for the physical display. Each cell is a separate
median in milliseconds.

| Stage | Floor | CPU | Metal | CPU only |
| --- | ---: | ---: | ---: | ---: |
| Spawn through readable | 118.42 | 174.17 | 179.79 | 182.15 |
| Spawn through entry | 5.46 | 6.84 | 6.86 | 6.79 |
| Entry through AppKit call | included below | 9.30 | 7.90 | 9.46 |
| Shared application | 73.97 | 67.86 | 67.66 | 64.56 |
| Policy and launch | 1.26 | 1.64 | 1.58 | 1.59 |
| Create window | 25.68 | 40.27 | 35.55 | 39.07 |
| Configure views | included in final draw | 1.20 | 1.39 | 1.20 |
| Attach through layout start | | 6.67 | 12.12 | 14.46 |
| Visible layout | | 4.45 | 4.44 | 4.41 |
| Submit | 5.54 | 31.71 | 17.09 | 30.21 |
| Return through readable | | 0.15 | 17.62 | 0.15 |

CPU submission took 11.94 ms to prepare commands, 0.12 to acquire
the surface, 1.19 to draw, 0.04 to update the layers and 18.23 to flush
and return. The reader already starts the watch and read before AppKit.
The shaper owns main-thread state. I left it there. No glyphs go to disk.

In a separate series at load 6.57 to 8.16, preparing a default-size
2x surface and ASCII Charter masks in parallel
won 23 of 40 pairs with a median paired saving of 8.07 ms. In the previous
40 pairs at load 9.46 to 14.29 it also won 23, saving 4.95 ms per pair.
Preparing the surface cut the raster stage by 0.61 ms. This reserves a surface
before the actual screen scale is known. Neither series established a
consistent end-to-end gain. Loading PDFKit at print time won 20 of 40
and cost 0.73 ms per pair. Deferred window backing won 19 of 40 in the
earlier series and cost 0.79 ms. These trials stay in the measuring copy.

The CPU path made zero device or shader requests. The Metal control
requested both. The release reader has no direct Metal.framework link.
dyld still reported Metal.framework in the floor and both CPU builds.
The CPU-only experiment removed device creation and the GPU draw loop
and let the release compiler discard unused code. Its binary contained no
device entry points or embedded shader names. The instrumented CPU-only
build won 15 of 40 starts and cost 7.45 ms per pair. The earlier
six-way run put CPU only at 177.33 ms against 170.06 ms with both
backends compiled in. The paired median in that run was within 0.03 ms.
The uninstrumented executable shrank by 231,961 bytes, from 3,968,027
to 3,736,066, excluding Info.plist. I kept both backends.

A pilot with a newline appended to the path timed out before it could
show words. The driver now writes just the path. One later launch hit
the activation guard. tools/proofs retried it.

### Ten native tabs

The old inactive driver set a test pointer and sent a window to the
back. AppKit selected the intended tab only 27 times in 270 attempts on
each renderer. This invalidates that driver as a native switching test.
The new probe selects the tab through NSWindowTabGroup, then checks
selectedWindow after every switch. Both renderers passed 270 of 270.
The app still uses its normal foreground behavior outside the driver.

The ten generated files each start with a distinct heading followed
by spikes/page/sample.md. The route visits all 90 directed pairs three
times. Times include selection, serving the desk and submission or the
Metal fence. Rest is the task footprint 2.2 seconds after opening the
last tab. Peak is the largest sample taken every ten switches or at rest.

| Driver | Draw | Load | Median ms | p95 ms | Selection alone p95 ms | Rest MiB | Peak MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Native | CPU | 6.14 | 15.30 | 18.68 | 8.10 | 167.94 | 168.59 |
| Native | Metal | 5.98 | 14.90 | 18.07 | 6.91 | 178.27 | 312.83 |
| Old control | CPU | 5.60 | 1.58 | 6.10 | 4.70 | 64.33 | 87.20 |
| Old control | Metal | 5.28 | 2.88 | 8.43 | 4.89 | 74.44 | 231.50 |

The native runs missed 4 ms and 80 MiB. In a separate trial I disabled
window animations and implicit changes in the selection group. CPU p95
was still 18.94 ms with 171.27 MiB at rest at load 5.30. I dropped that
change. Selecting the window alone exceeded the entire time budget. On CPU the footprint grew by roughly
13 MiB per additional native window after the third. These measurements
do not identify which AppKit or renderer allocations account for it.

### Window and recovery checks

On suspension, the CPU path detaches both strips and keeps at most two
surfaces up to 12 MiB each for one second. Reuse requires the same size,
atlas generation and commands, or a writable buffer and a new damage
comparison. A full opaque draw can use the original list without a
separate clear. A failed surface allocation leaves the previous picture
attached. The shell schedules a retry for that window after 50 ms.

At load 5.16, 7.62, 9.70 the inactive CPU driver passed 13 scenarios.
It delivered a Finder-style URL to the delegate before finishLaunching,
opened two independent windows, covered the reader with another window,
minimized it and hid the app. While suspended, three changes triggered
no submissions. The first round back submitted the changed page. It
posted screen sleep and wake notifications within the process. It also
checked composition through NSTextInputClient, caret blink, spelling,
drag autoscroll and find matches after scrolling.

Scale changes used the view callback with injected 1x and 2x values.
Changing the app appearance exercised the system appearance observer.
The full-screen test called the delegate and resized the window. It
did not change Spaces, global settings or physical displays.

Three 120 Hz sweeps on a generated 60-paragraph file at load 4.98 to
5.15 had p95 times of 7.97, 11.75 and 9.19 ms. They missed 1, 9 and 8
deadlines out of 120. All 360 sizes submitted words and matched the
requested backing dimensions. A separate sweep compared the painted
rows with full redraws. These checks cover layer geometry and pixels
through submission. They cannot verify presentation on the display.
The worst 29.17 ms request spent 26.05 ms after the window resize call,
and the next request already started 20.85 ms late.

The first fault test quit before requesting a save. The draft journal
held the edit. With an explicit save, separate failures of the command
list, glyph storage, history, scratch space, comparison buffer and
offscreen pixels kept the expected CRLF file. The first window fault test exposed a missed
retry for tabs created hidden. The new test denies all new surfaces
during resize, restores allocation, waits for submission and checks
the saved bytes. These are injected allocation failures. They cannot
rule out process termination under system-wide memory pressure.

On CPU, seeds 16127, 16741, 17209 and 17881 each verified 50,000 mixed
steps at load 11.64, 11.48, 11.43. The kill test at load 14.47, 12.22,
11.70 used offset 27449 and recovered an allowed version after all 1,000
interruptions across 18,686 acknowledgements. These runs cover the
headless editor and recovery code. The subsequent full-window clear
optimization has no effect on headless rendering.

The 20-minute CPU soak started at load 12.96, 10.93, 11.29. It ran
24,000 ticks at 20 Hz, alternating two illustrated readers, scrolling,
changing themes and editing and undoing in a third pane. These are
headless panes, so this run cannot measure native tab overhead.
Every hundredth repaint matched a fresh draw, 286 comparisons in all.
From minute one, 115 ten-second footprint samples ranged from 36.78 to
37.44 MiB, a spread of 0.66 MiB. I stopped an earlier run when releasing
and recreating the reference buffer introduced an 11.31 MiB swing. The
completed run kept one reference buffer throughout.

### Verification in the third round

At load 5.45, 7.41, 9.54 all 26 default tools/proofs checks and the
separate open_policy.py and commands.py checks passed on both
renderers. All six allocation fault cases then passed on CPU.

The 80 headless picture pairs at starting load 6.06, 8.73, 10.11
differed by at most one level per channel. All 20,000 randomized frames
matched the full redraw. The three paint tests passed. The app, ui and
paint passed check. The app and paint passed lint with zero findings.
The three changed Objective-C translation units passed Clang with
-Wall -Wextra -Werror. The timings above precede a debug-only change
that skips a comparison if the reference allocation fails.

### Reproduce the third round

Run from blood. The queue wrapper from the second round works here too.
For APP use the absolute release executable from app/alone. Build
build/read_pdf with the command in Verification before running the
default proofs. All windows run inactive through tools/proofs.

```sh
out="$PWD/build/measure"
READER_PAINT=prepare READER_PRINT_TRIAL=1 run_paint_check 4 130 python3 -B app/proof/measure.py
READER_PAINT=only run_paint_check 4 130 python3 -B app/proof/measure.py
STARTS="floor probe only metal" run_paint_check 4 210 tools/proofs "$out" starts.py
STARTS="floor probe warm lazy only metal" run_paint_check 4 270 tools/proofs "$out" starts.py
run_paint_check 4 60 tools/proofs "$out" tab_pairs.py
SMD_TAB_CONTROL=1 run_paint_check 4 60 tools/proofs "$out" tab_pairs.py
run_paint_check 4 90 python3 -B app/proof/editor_measure.py life
run_paint_check 4 90 tools/proofs "$PWD/build/life" life.py
run_paint_check 4 90 python3 -B app/proof/editor_measure.py faults
run_paint_check 3 1290 python3 -B app/proof/soak.py 1200
READER_PAINT=pictures run_paint_check 4 210 python3 -B app/proof/measure.py
SIMPLEMD_BLOOD_DRAW=cpu run_paint_check 5 295 python3 -B app/proof/editor_measure.py mixed 50000 16127 16741 17209 17881
SIMPLEMD_BLOOD_DRAW=cpu run_paint_check 5 345 python3 -B app/proof/editor_measure.py kills 1000 27449
for mode in cpu metal; do
    SIMPLEMD_BLOOD_DRAW=$mode run_paint_check 4 200 tools/proofs "$APP"
    SIMPLEMD_BLOOD_DRAW=$mode run_paint_check 4 120 tools/proofs "$APP" open_policy.py commands.py
done
```

## Second round checks

I used the M4 Pro and a release build. On the 900 by 820 point window
the CPU renderer uses device pixels at 2x. The executable grew by
34,464 bytes, from 3,933,579 at ebeb245 to 3,968,043 at a3af8fd.
At load 16.00, 13.46, 14.28 both renderers passed all 26 default
proofs and the separate open_policy.py and commands.py checks. Each
also matched four fresh renders in atlases.py. The app, ui and paint
passed check. The app and paint passed lint and
all three paint tests passed. Both changed Mac translation units passed
Clang with -Wall -Wextra -Werror.

### Window scrolling

I alternated Metal, CPU and the CPU copy control, then reversed the
order on the next pass. Each of five runs per path scheduled 120
requests at 120 Hz, each scrolling 42 points. The generated inputs
were 70 paragraphs, 70 code and table sections, and a 5,000,000-byte
file of headings and cabin sentences. One-minute load ranged from
7.35 to 11.13. Each cell gives the median of five runs.

| Input | Renderer | Scroll MiB | Rest MiB | p95 ms | Late per 120 | Process mJ | Idle mJ |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Prose | Metal | 178.49 | 64.31 | 5.206 | 1 | 1634.11 | 0.91 |
| Prose | CPU | 55.39 | 55.69 | 2.013 | 0 | 535.24 | 0.75 |
| Code and tables | Metal | 178.70 | 64.74 | 9.159 | 9 | 1646.10 | 0.87 |
| Code and tables | CPU | 55.19 | 55.56 | 3.816 | 0 | 1281.82 | 0.72 |
| 5 MB | Metal | 192.19 | 78.05 | 3.702 | 0 | 619.21 | 0.94 |
| 5 MB | CPU | 68.05 | 68.70 | 1.996 | 0 | 515.23 | 0.72 |

Memory is the largest sampled task footprint during the run, sampled
every 20 requests and at the end. The largest CPU sample across all
runs was 68.56 MiB. Rest follows a jump and a 2.2 second pause. Idle
energy covers the last 1.1 seconds. Process energy uses ri_energy_nj.
Across all requests CPU was late 0 of 1,800 times. Metal was late
17 times on prose, 54 on code and tables and zero on 5 MB. Late
means over 8.33 ms through readiness. Physical presentation is unknown.

Moving rows cost 622.10, 1321.09 and 580.09 mJ in the same order.
The wrapped path used less energy on every input. The copy control
used less memory on 5 MB at 57.49 MiB. I kept the wrapped path.

| Input | Renderer | GPU mJ scroll / idle | WindowServer CPU ms scroll / idle | Metal GPU ms |
| --- | --- | ---: | ---: | ---: |
| Prose | Metal | 1143 / 500 | 530 / 427 | 219.48 |
| Prose | CPU | 706 / 616 | 560 / 527 | 0 |
| Code and tables | Metal | 1293 / 673 | 550 / 455 | 257.23 |
| Code and tables | CPU | 548 / 715 | 490 / 455 | 0 |
| 5 MB | Metal | 22299 / 21826 | 450 / 427 | 55.22 |
| 5 MB | CPU | 20275 / 22340 | 560 / 482 | 0 |

The parent sampled the whole GPU and WindowServer over the scroll
interval and normalized their idle readings to one second. The GPU
counter sometimes returned zero and idle use exceeded 22 J on 5 MB.
Other applications shared the GPU. These readings cannot establish
system energy savings. Metal GPU time sums the app's own command
buffer intervals. Both paths still use the compositor.

One earlier code run lost 19 submissions when the pool could not supply
a writable buffer. The fix releases our reference to a busy buffer
and draws into a new one. Core Animation keeps its reference. I reran
the whole series. No submission failed. The copy control retired one
busy buffer and the wrapped path needed none. A separate debug pass
forced the busy case on frame 20. All 124 draws, including 120 scrolls,
matched full CPU draws. One earlier launch stopped with active 1.
The guard waited and retried.

The inactive driver requested 200 switches across ten tabs.
The [native selection check](#ten-native-tabs) supersedes these figures. Median and p95
were 2.51 and 8.61 ms on CPU, 2.08 and 7.36 ms on Metal. The inactive
proofs exercised editing, tab changes and scripted resize. Physical
input methods, two displays at different scales, sleep and wake,
full screen and dragging a window edge remain unverified.

### Launch stages

I started the reader with spikes/page/sample.md in 20 alternating
pairs. The last run began at load 10.70, 13.53, 14.10. The one-minute
load ranged from 10.65 to 11.89 during launch. The parent took a
timestamp before spawn. The reader stopped its clock at the first
frame with words, after the GPU fence or CPU submission and transaction
flush. Each row has its own median in milliseconds.

| Stage | Metal | CPU |
| --- | ---: | ---: |
| Spawn to readable | 163.47 | 162.64 |
| Spawn to run | 7.10 | 7.18 |
| Run to AppKit | 7.36 | 8.26 |
| NSApplication sharedApplication | 62.30 | 61.88 |
| Policy and delegate | 0.19 | 0.19 |
| finishLaunching | 0.90 | 0.92 |
| Test policy and previous front app | 0.54 | 0.56 |
| NSWindow creation | 30.25 | 39.32 |
| Configure window and views | 1.58 | 1.19 |
| Scale and layer setup | 0.02 | 0.01 |
| Attach through layout start | 6.84 | 7.05 |
| Visible layout | 4.59 | 4.52 |
| First submission | 17.83 | 30.38 |
| Submission return to readable | 16.53 | 0.16 |

CPU used 12.10 ms for command preparation including glyph masks and
18.05 ms for the first buffer, draw and presentation together. It
reserves mask storage without clearing the whole bank. Metal prepares
its device while AppKit starts. Its shorter submission leaves a longer
wait at the fence. CPU finished first in 11 pairs, with a median paired
saving of 1.46 ms. Both paths missed 120 ms.

The first series at load 10.61 to 13.28 put CPU at 176.88 ms against
175.25 for Metal, ahead in eight pairs. I also tried deferred NSWindow
backing allocation on Metal in each series. It saved 1.18 ms per pair
in the last series and cost 4.99 ms in the first. I kept the existing
AppKit order. The result gives no reliable launch win.

### Typing

I took the median of five alternating runs. Each cell gives the p95
in milliseconds for 100 insertions at the start, middle and end of
a disposable file, in that order. The headless editor sent each change
through the text client and awaited a finished offscreen frame. Machine
load ranged from 16.00 to 18.64. This excludes the physical display.

| File | Metal | CPU |
| --- | ---: | ---: |
| Prose | 6.991 / 5.994 / 6.126 | 0.909 / 0.391 / 0.135 |
| Code and tables | 4.917 / 5.942 / 5.780 | 0.210 / 0.303 / 0.142 |
| 5 MB | 5.835 / 6.154 / 6.430 | 0.289 / 0.547 / 0.180 |

### Pixels and recovery

At load 12.76, 13.74, 15.13 the debug run compared 20,000 generated
frames with full CPU draws. It used seed 795261 and three independently
aged buffers, two wrapped and one contiguous. Changes included glyph
insertions and deletions, selections, scrolling, fixed controls, colors,
dimensions and scale. All visible BGRA bytes matched. An early version
recursively split overlapping rectangles until it exhausted the stack.
The grid removed that recursion. An earlier size query returned zero
before the first buffer existed. That produced an empty page and a NaN
scrollbar origin. The query now uses the window's pixel dimensions.

The first picture set combined five fixtures with four palettes in
light and dark mode, at 1x and 2x. All 80 decoded RGBA pairs differed by
at most one level per channel. I used a 901 point width and a half-point
scroll request. The fixtures cover prose, checkboxes, code, tables, a
strike, formulas, MDX, a generated image and a diagram with a dashed
edge. The fixes included the half-pixel halo of rounded rectangles,
all four image corners, and filtering of scaled symbols and pictures.
The result covers headless output. It cannot establish compositor
placement or display color management.

At load 10.97, 14.47, 14.46 I repeated the comparison with 40 distinct
documents. Eight different introductions changed the layout of each
fixture. Widths ranged from 641 to 921 points. Each document used one
of the eight themes and both scales. The largest difference across
these 80 pairs was one level. No page needed an exception.

On the CPU path at load 15.85, 12.78, 15.42, seeds 7021, 7643, 8891
and 9901 each completed 50,000 mixed operations. The run included
marked text, reloads, reopens and saves. At load 18.08, 13.84, 15.55
the kill test used offset 7271 and checked all three documents after
each of 1,000 interruptions. It recorded 18,873 acknowledgements.
Every recovered version was allowed. These were process kills.
The later busy-buffer change applies only to window presentation.

### Reproduce the second round

Run each command from blood on its own turn in the queue. The scripts
generate inputs and private profiles. The window driver uses tools/proofs
before each launch, including the 200-switch tab run. The first two
commands compare decoded channels with Pillow and NumPy.

```sh
run_paint_check() { ~/.local/bin/mac-slot run --project Simple-md-Blood --gb "$1" --limit "$2" -- "${@:3}"; }
READER_PAINT=pictures run_paint_check 4 210 python3 -B app/proof/measure.py
READER_PAINT=gallery run_paint_check 4 140 python3 -B app/proof/measure.py
READER_PAINT=windows run_paint_check 4 340 tools/proofs "$PWD/build/measure" measure.py
run_paint_check 4 210 python3 -B app/proof/editor_measure.py paint
SIMPLEMD_BLOOD_DRAW=cpu run_paint_check 5 300 python3 -B app/proof/editor_measure.py mixed 50000 7021 7643 8891 9901
SIMPLEMD_BLOOD_DRAW=cpu run_paint_check 5 340 python3 -B app/proof/editor_measure.py kills 1000 7271
```

## First experiment at ebeb245

The following measurements describe the earlier disposable build.

The shared part is paint.draw. It accepts a list in device pixels, a
read-only bank of masks and pictures, and rows of BGRA memory. It splits
the rows among Blood tasks. Opaque spans use eight-lane SIMD stores.
For text it blends in linear light with the same polarity adjustment
as the shader. A straight stroke uses the midpoint as its control point.

The experiment reuses the Mac shaper and rasterizes glyphs and symbols
once per cache entry. The former app/native/paint.inc had 239 lines, including
the frame timer and comparison code. app/proof/paint.py patches only
the disposable measurement copy. Its adapter handles one document
window at one scale for a short run. The ordinary app at that revision had no dependency on paint.

## Without a window

I ran the release build on the M4 Pro at load 10.23, 10.00, 8.34.
Each time is in milliseconds, with one warmup and 20 measured draws.
The pictures use spikes/page/sample.md with the default 2x scale.
Metal rendered first in light mode and second in dark mode. The times
cover CPU drawing from prepared commands, excluding layout, shaping,
glyph rasterization and PNG encoding.

| Pixels | Full light median / p95 | Full dark | One letter | Scroll |
| --- | ---: | ---: | ---: | ---: |
| 1800 x 1640 | 1.773 / 1.907 | 1.839 / 2.032 | 0.079 / 0.086 | 0.396 / 0.418 |
| 5120 x 2880 | 5.406 / 5.544 | 5.329 / 5.705 | 0.095 / 0.102 | 1.288 / 1.406 |

For the last two columns I used the generated cabin note in paint.py.
I inserted an s at the end of a short paragraph. The reference frames
give the 20 affected rows before timing. The scroll moves the existing
pixels by 84 rows, keeps the footer, and redraws the exposed strip and
24-pixel scrollbar gutter. The first attempt moved the scrollbar too
and failed the byte comparison at the top of the page. After the gutter
fix every incremental frame matched the corresponding full CPU draw.
The window trial redraws whole frames. It has no damage tracker.

I allowed two levels per 8-bit RGBA channel for rounding the sRGB
lookup table and the GPU blend. One pixel beyond that fails the page.
I compared decoded channels with Pillow and NumPy. The initial
ImageMagick output was fractional and unsuitable for this count.

| Picture | Changed pixels | Above two | Largest difference |
| --- | ---: | ---: | ---: |
| 1800 light | 2278 | 115 | 23 |
| 1800 dark | 3402 | 118 | 87 |
| 5120 light | 6351 | 315 | 23 |
| 5120 dark | 8216 | 473 | 87 |

Early renders omitted borders and symbols because the icon staging
check required a GPU texture. Both are now drawn. The worst remaining
pixel at 291,942 on the smaller page is on the checkbox edge. The CPU
clips work to the pixel centers inside the box. Metal shades outside
the box as well for fractional edge coverage. The sample has no image
or stroke commands. Package tests exercise those paths. They do not
prove image filtering, arbitrary nested clips, dedicated oversized
glyphs, fractional text motion, dashed lines or complete shader parity.

## In a window

I alternated order on each pair. The M4 Pro started at load 13.03,
10.88, 8.91. I used a 900 by 820 point inactive document window at
2x. Each process had a private profile. The instrumented app used the
original menu timing for both renderers. Metal drew into its usual
layer. Paint used a plain CALayer and up to three IOSurfaces. It
skipped device creation and reused the existing CoreText glyph cache.

The generated 5,000,000-byte file repeats a heading and ten cabin
sentences. Each of three pairs scheduled 120 requests at 120 Hz.
The clock ran from the requested time through the Metal fence or
the CPU draw and transaction flush. These are readiness measurements.
The display supplied no usable physical presentation times.

| Run | Load | Scroll MiB | Rest MiB | p95 ms | Late | CPU ms | Process mJ | Idle CPU ms | Idle mJ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Metal 1 | 13.33 | 194.28 | 80.19 | 12.543 | 74 | 177.365 | 780.848 | 0.633 | 0.870 |
| Paint 1 | 12.50 | 69.27 | 69.49 | 2.439 | 0 | 375.772 | 1772.058 | 0.367 | 0.691 |
| Paint 2 | 12.50 | 69.41 | 69.66 | 1.726 | 0 | 379.770 | 1780.979 | 0.424 | 0.853 |
| Metal 2 | 12.30 | 193.52 | 79.39 | 4.147 | 0 | 234.028 | 1080.624 | 0.483 | 0.888 |
| Metal 3 | 9.19 | 193.89 | 79.80 | 6.455 | 1 | 362.369 | 1827.135 | 0.467 | 0.845 |
| Paint 3 | 8.78 | 58.34 | 69.88 | 1.860 | 0 | 390.934 | 1713.205 | 0.352 | 0.687 |

Scroll memory is the largest task footprint sampled every 20 frames
and at the end. Rest is 2.2 seconds after a jump to the middle.
Idle counters cover the last 1.1 seconds. CPU time sums user and
system time. Energy is the change in proc_pid_rusage ri_energy_nj
for this process. It excludes a whole-machine or wall-power comparison.

Paint stayed 10.59 MiB below 80 at its largest sample. Median scroll
footprint fell by 124.62 MiB. Pooled p95 was 1.866 ms against 11.804
for Metal. No Paint request missed 8.33 ms. Metal missed 75 of 360,
74 in the first run. Neither renderer reported drops. The variation
between Metal runs makes a fixed speed ratio unreliable.

Paint used 379.77 ms of CPU against 234.03 ms at the median. It spent
1772.06 mJ against 1080.62, 64% more. Repainting all rows in parallel
keeps the elapsed time short but occupies several cores. The process
energy comparison alone misses the goal. Pictures and launch also
missed. Metal stays on.

## Start

I launched the inactive reader with spikes/page/sample.md in 20 pairs
per comparison. The parent reads mach_absolute_time before spawning
the executable. The child uses the same clock when the first page with
words is ready. This includes process creation, excluding Finder and
physical presentation. I discarded the pilot's cross-process launch
times because its Python monotonic clock had a process-relative origin.

With the original menus, the Metal median was 205.42 ms and Paint
225.83 ms. Paint was faster in 9 pairs. The median of paired differences
was 4.26 ms slower. One-minute load ranged from 12.94 to 16.63.

I also moved construction of the native menus out of AppKit launch.
The delegate still accepts file opens during startup. The document
app asks for the base menus when it installs its commands. Other ui
clients keep their original startup order. The shell gained 11 lines
and the app gained two. The probe also requests the menus after the
first timestamp if the command loop has not requested them yet.

| Stage, median ms | Original Metal | Deferred menus |
| --- | ---: | ---: |
| Spawn through readable | 209.45 | 189.95 |
| Spawn through entry into run | 7.23 | 7.12 |
| Run through entering AppKit | 8.20 | 7.91 |
| AppKit through window and layer setup | 138.07 | 113.86 |
| Window setup through visible layout start | 16.34 | 15.32 |
| Visible layout | 4.78 | 4.65 |
| Submission | 14.95 | 18.55 |
| Submission return through readiness | 18.67 | 19.92 |

Each stage has its own median. One-minute load ranged from 13.79 to
14.92. The change was faster in 15 of 20 pairs. Median paired saving
was 18.59 ms. The new launch median still exceeds 120 ms by 69.95 ms.
The earlier bare-window comparison used another load and a clock that
started inside the process. It cannot isolate a fixed 40 ms here.
The work before drawing includes file watches, settings, the initial
theme and text metrics. The reader already overlaps reading and Metal
setup with AppKit. I kept the watch before the read so a replacement
during launch still triggers another read.

## Reproduction

Run from blood in separate queue jobs. The window command writes
build/measure/windows.txt and the per-process logs. Each launch goes
through tools/proofs again. The early-menu control is confined to the
measurement copy.

```sh
READER_PAINT=pictures ~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 180 -- python3 -B app/proof/measure.py
READER_PAINT=windows ~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 295 -- tools/proofs "$PWD/build/measure" measure.py
```

## Verification

I ran these checks through mac-slot with the default renderer. The
release executable came from app/alone. APP below is its absolute path
and PROJECT is the shared simple-md-blood project. TMPDIR pointed into
this checkout's build folder. The window run used 4 GB at starting
load 23.04, 14.86, 11.04. All 26 window proofs passed. All 120 file
copies kept their expected bytes and metadata. Four shared atlas pages
matched fresh renders. The policy and menu probes passed separately
at load 17.68, 14.57, 11.13.

```sh
clang -fobjc-arc -Wall -Wextra -Werror -framework Foundation -framework PDFKit -framework CoreGraphics app/proof/read_pdf.m -o build/read_pdf
app/alone build app.main --release -o simplemd-blood
tools/proofs "$APP"
tools/proofs "$APP" open_policy.py commands.py
python3 -B app/proof/real.py "$APP" "$PROJECT"
python3 -B app/proof/atlases.py "$APP"
```

The first output proof lacked build/read_pdf. Compiling the existing
helper fixed it. The app and paint passed check and lint. Session
passed check, lint and 24 native release tests with a 150 second
per-test timeout in pkg/session/alone. Four app tests passed.
The UI check passed. UI lint reported 102 advisories in unchanged
Blood definitions. No UI Blood definition changed.

The combined paint, UI menu and Mac smoke selection passed 30 of 31.
The offline shader test returned 72 because Command Line Tools could
not find metal. With DEVELOPER_DIR set to the installed Xcode, its
launcher reported a missing Metal Toolchain. The test then took its
built-in early return. Offline shader compilation remains unverified.
The embedded library check and native Metal smoke passed. The separate
slab, layout, motion and accessibility selection passed 144 of 144.

I reran the headless safety checks after the menu change, one queue
job each with 5 GB. At load 12.95, 13.53, 11.27, seeds 17, 51, 227
and 1229 verified 50,000 steps each in 111.69 seconds. At load 11.55,
12.73, 11.46, all 1,000 kills recovered an allowed version across
18,335 acknowledgements in 213.81 seconds. These are process kills.
They do not test loss of power.

```sh
python3 -B app/proof/editor_measure.py mixed 50000
python3 -B app/proof/editor_measure.py kills 1000
```
