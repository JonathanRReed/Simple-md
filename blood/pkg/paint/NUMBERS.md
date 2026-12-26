# Drawing the page on the processor

Metal is the default. Set `SIMPLEMD_BLOOD_DRAW=cpu` before starting the
ordinary app to try the CPU path. The switch applies to all its windows.
Both paths use the same document commands and CoreText glyphs.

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
exports always keep the rows contiguous. A hidden tab gives up its
buffers when the shell retires the layer. A new scale or a reused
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

Each renderer switched 200 times across ten tabs. Median and p95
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
