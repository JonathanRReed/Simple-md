# Reader measurements

Apple M4 Pro, macOS 27.4, 26 December 2026. Run from blood.

```
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 180 -- python3 app/proof/measure.py
```

The script builds the release executable and an instrumented release copy. It uses disposable settings, an inactive 900 by 820 point window, the normal reader loop and the GPU fence. Each column is a fresh process. Initial load averages were 2.73, 2.54 and 3.10. The one minute average ranged from 2.85 to 3.82 during the runs.

| Measurement | Run 1 | Run 2 | Run 3 |
|---|---:|---:|---:|
| Cold sample, first readable frame, ms | 183.23 | 174.65 | 168.60 |
| Sample at rest, MiB | 58.89 | 57.42 | 57.72 |
| Sample idle CPU, ms in 1.1 s | 0.717 | 0.463 | 0.450 |
| 5 MB open, first readable frame, ms | 5.64 | 5.53 | 5.29 |
| 5 MB open, full document, ms | 15.67 | 15.36 | 14.83 |
| 5 MB scroll at 120 Hz, p95 ms | 4.74 | 4.75 | 6.12 |
| GPU deadlines missed out of 120 | 0 | 0 | 0 |
| Jump to estimated middle, ms | 8.75 | 8.44 | 7.67 |
| 5 MB during scroll, MiB | 274.45 | 274.66 | 274.75 |
| 5 MB after scroll at rest, MiB | 76.36 | 76.55 | 76.63 |
| 5 MB idle CPU, ms in 1.1 s | 0.698 | 0.710 | 0.763 |
| 50 MB open, first readable frame, ms | 5.37 | 7.46 | 5.18 |
| 50 MB open, full document, ms | 40.00 | 38.87 | 38.95 |

## What counts

Cold time starts inside run before the text and window hosts connect. It excludes process loading and argument parsing. It ends after the first frame with text clears the Metal fence. The file is spikes/page/sample.md. Pictures and diagrams can still be arriving. The background window starts hidden and is ordered behind other windows, so the shell uses its synchronous pre-show presentation path. The display callbacks returned zero timestamps. This establishes neither physical frame delivery nor foreground latency.

Warm time starts at open_file in an empty running window. The generated files contain headings and paragraphs repeated to 5,000,000 and 50,000,000 bytes. Each scroll requests 42 points every 1/120 second. The 95th percentile is the 114th of 120 sorted times from the scheduled request to GPU completion. The renderer reported zero drops. The fence wait is active during sampling. Idle CPU uses getrusage during a separate blocking loop after 1.1 seconds of settling. Memory is TASK_VM_INFO physical footprint divided by 1,048,576, as in spikes/glass. The executable and Info.plist total 2,845,756 bytes before stripping. No signed bundle or installed app was measured.

## Targets and remaining costs

- Cold start missed 120 ms by 49 to 63 ms. AppKit and the window took 90 to 103 ms before renderer creation. The window was ready after 103 to 121 ms. Parsing the sample took under 1 ms. The first text frame and GPU completion then took 62 to 70 ms. Preparing a Metal command alongside AppKit helped little. The corresponding three runs before that change took 197, 167 and 181 ms at one minute load 3.06 to 3.24. Even a 10 ms window saving would leave about 45 ms to remove from first draw at the median.
- Both previews met 16 ms. Previously the 50 MB first frame took 18.32, 18.01 and 18.28 ms at load 2.03. It waited for all bytes and the text index. Reading 48,000 bytes through the same file checks now lets the page draw during that work. The full 50 MB still costs about 23 ms beyond the target. The full read and text index took 10 to 12 ms and parallel parsing another 7 to 8 ms before surveying and replacing the preview. The large proof checks a saved place at the end and a zero byte beyond the prefix.
- The sample met 60 MiB at rest. The icon atlas starts at 1 MiB instead of 4. The 5 MB case is about 16.5 MiB over that goal. Its footprint grew about 32 MiB between requesting the document and completing the first frames, including file storage and the document and Markdown indexes. Graphics account for 206 MiB while scrolling and 8 MiB at rest. A smaller icon atlas alone cannot close the gap on a large file.
- Idle CPU missed literal zero. The app blocks for events when quiet. These samples include measurement calls and AppKit wakeups. At most 0.07% of one core was charged over each interval. The test cannot separate that overhead from reader work or establish long term idle behavior.

## Shared renderer, 26 December

On an M4 Pro running macOS 27.4 I ran the following in the worktree based on
`4cdbeea`, with the renderer and reader changes. Each column is a fresh
process. The queue started at load 7.90, 7.88, 6.39. The one-minute load
was 7.67 to 7.90 for the cold samples and 7.21 to 7.27 for the 5 MB samples.

```sh
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 285 -- app/proof/start
```

The times below are cumulative milliseconds. Rows overlap because the
worker reads and parses while the main thread creates the window. Another
worker opens the Metal pipelines and clears the first glyph texture.

| Milestone | 1 | 2 | 3 |
|---|---:|---:|---:|
| Default font metrics ready | 7.6 | 6.4 | 6.8 |
| Enter AppKit setup | 7.6 | 6.4 | 6.8 |
| Sample read | 7.9 | 6.5 | 7.0 |
| Text indexed | 8.0 | 6.5 | 7.0 |
| Markdown parsed | 8.3 | 6.6 | 7.1 |
| Initial block estimates, title and count ready | 8.4 | 6.7 | 7.1 |
| Metal worker finished | 16.1 | 14.5 | 15.9 |
| Window and layer created | 88.7 | 88.9 | 126.6 |
| Window attached | 96.2 | 93.5 | 140.1 |
| Begin visible layout | 100.2 | 96.5 | 143.2 |
| Begin Metal submission | 104.5 | 100.8 | 147.8 |
| Return from submission | 115.9 | 113.2 | 161.0 |
| Readable frame, GPU fence | 127.13 | 127.42 | 173.41 |
| Bare window, GPU fence | 95.9 | 94.8 | 86.8 |
| Sample at rest, MiB | 48.24 | 46.55 | 46.75 |
| 5 MB after scroll at rest, MiB | 67.63 | 67.72 | 67.81 |
| 5 MB scroll p95, ms | 4.00 | 5.61 | 4.00 |

The median fell from 174.65 to 127.42 ms. It missed 120 ms by 7.42 ms
and took 32.62 ms more than the median bare window. The third run spent
about 120 ms in AppKit setup and window creation alone. The bare program
clears an 880 by 600 window and starts at main. The reader uses the sample,
dimensions and timing boundary described above. Neither measures when a
person sees the text. The shell still initializes its system menus. The
app fills its menus later. CoreText shaping still runs on the main thread.

The reader met 50 MiB for the sample and missed 60 MiB for the 5 MB file.
Only 4.41 MiB of that file's resting footprint was graphics. The reader
skips copying the entire source for a definitions lookup if the Markdown
index has none. While scrolling, the three runs used 265.88 to 266.08 MiB,
including 202.88 MiB of graphics. No scroll request missed its deadline.
The 5 MB full opens took 14.36, 19.77 and 14.77 ms. The 50 MB full opens
took 30.81, 36.68 and 30.46 ms.

With the release binary, `app/proof/atlases.py` compared each shared frame
with a fresh renderer. Latin text, 520 Chinese characters, 250 emoji code
points and the original Latin text again each had zero differing pixels.

I ran `app/proof/picker BINARY` in the same queue job at load 7.08, 7.64,
6.42. With two saved tabs the five empty-query runs took 0.58 to 5.54
microseconds for Open Quickly and 2.00 to 10.88 microseconds for the
palette. This times command dispatch through building the first list.
It excludes drawing, display time and the asynchronous folder scan.

At load 6.75, 7.56, 6.40, `python3 -B app/proof/writer.py BINARY` made
7,858 writes in one 380 ms loop. Every 32nd write replaced the file and
the others appended. The locked reader showed the final 2,596 bytes,
finished zero points from the bottom, refused to enter Source and cleared
the marks. The test checks the final state and the unchanged bytes on disk.
It does not establish a latency bound during the burst.

## Reader print and PDF, December 26

I used mac-slot with 4 GB and 275 seconds on the M4 Pro. Run these from
blood with the release binary, project folder and private TMPDIR from NEXT.md.

```sh
clang -fobjc-arc -Wall -Wextra -Werror -framework Foundation -framework PDFKit -framework CoreGraphics app/proof/read_pdf.m -o build/read_pdf
python3 -B app/proof/paper.py "$bin" "$project" large
python3 -B app/proof/paper.py "$bin" "$project"
tools/when-free app/proof/output "$bin"
app/proof/printed "$bin"
```

One 5,000,000 byte note took 3.48 seconds. Peak child RSS was 94,846,976
bytes and the PDF was 16,430,412 bytes at load 4.71, 5.91, 7.84. This
includes starting the process, returning Copy text and writing the file.
The separate text readback passed.

One pass over the 120 real.py copies started at load 4.50, 5.84, 7.81.
After NFKC normalization and removal of whitespace, all 120 matched the
PDF structure tree's ActualText. PDFKit character bounds and Poppler word
bounds stayed on the page. Poppler raw extraction matched 115. It dropped
variation selectors in cases 20 and 22 and word joiners in 50 and 86.
It read 口 as 又 in 32. The script still fails on these differences.

Early runs included code labels, badge text and repeated headings in Copy.
The first matched 39. The single span test reader assumed an array and
aborted on case 26. It now accepts a single dictionary too. I saw missing
PDF object warnings with the older tag API and unresolved anchors. The
last run used the macOS 27 structure API and only linked known anchors.
Earlier macOS versions still need a check.

The pictures show the old reader at left and the exported first page at
right. Both appearances produced the same printed pixels. The last page
shows the repeated table header and wrapped code. Print uses that PDF.
The proof never opens a print dialog. A person needs to check Cmd-P,
paper choice and physical margins. Long exports block the main thread.
Diagrams print as source. The native code has 658 lines in app.m and
256 in paper.inc. The PDF reader is a separate test program.

## Reader themes

From blood under mac-slot, run `python3 -B app/proof/themes.py`,
`python3 -B app/proof/theme_pictures.py "$bin"` and
`tools/when-free app/proof/typography "$bin"`. One pass at load
7.16, 7.02, 7.67 checked all eight palettes. The lowest text contrast
was 4.511 to 1 in Solarized Light. The program checks the generated
reader colors against page, code, table, selection, button, alert and
search fills. It checks control ink at 3 to 1. It excludes decorative
rules, OS controls, diagrams, user pictures and composited screen pixels.
The old reader appears on the left of each pair. I checked both appearances
and added GitHub heading rules, table borders and alternating row fills.

## Reader with exports and split panes

I ran the release measurement on the M4 Pro after 287c83e, before Source
folding. The command was
`~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 285 -- tools/when-free app/proof/start`.
Load started at 7.14, 6.76, 7.13. Each column is a new process. As above,
the sample is spikes/page/sample.md. The 5 MB generated file repeats
headings and paragraphs. These are inactive window GPU fence times.

| Measurement | 1 | 2 | 3 |
|---|---:|---:|---:|
| First readable sample frame, ms | 343.87 | 125.04 | 133.26 |
| 5 MB at rest, MiB | 68.74 | 69.20 | 68.52 |
| 5 MB scrolling, MiB | 266.99 | 267.45 | 266.75 |
| Graphics while scrolling, MiB | 203.89 | 203.89 | 203.89 |
| Scroll p95, ms | 7.59 | 4.78 | 4.61 |
| Late out of 120 requests | 0 | 0 | 0 |

The median missed 120 ms, 60 MiB at rest and 120 MiB scrolling.
AppKit and window setup alone took about 251 ms of the slowest start.
No foreground presentation timestamps were available.

I tried two temporary changes in the isolated build from app/proof/measure.py
under tools/when-free with 4 GB and 195 seconds in mac-slot. Each ran three
times on the same files. With four Metal command buffers at load 5.96,
6.68, 7.04 the graphics reading stayed at 203.89 MiB. Keeping small
instance buffers and skipping unchanged layer sizes at load 5.84, 6.58,
6.99 raised it to 204.23 MiB. The Metal device reported 27,967,488 live
allocation bytes every 25 frames of the first scroll. This does not explain
all the memory charged to graphics. Neither experiment changed the app.

## Final PDF readback

I repeated the two paper.py commands above at b3626be in one mac-slot
job with 4 GB and 265 seconds. The 5 MB export took 3.65 seconds at
load 7.16, 8.09, 7.53. Peak child RSS was 83,214,336 bytes. The output
was 16,430,412 bytes. The large file passed text readback. The corpus
pass at load 8.10, 8.27, 7.60 passed all 120 tagged text and bounds
checks. Ordinary extraction again matched 115. The same five differences
listed above failed the final assertion. I saw no PDF object warnings on
this run.

## Metal memory by owner

On the M4 Pro with macOS 27.4 I used a queue slot with 4 GB and 190
seconds for each release run. The private TMPDIR was build/tmp. Each run
used three fresh processes per document. The window was inactive, 900 by
820 points at twice the resolution. The 5 MB file repeats headings and
paragraphs. Each process scrolled 120 times at 120 Hz. The first reading
follows the last GPU fence. The second follows two 1.1 second waits.

```sh
READER_RESOURCES=1 tools/when-free python3 -B app/proof/measure.py
```

The probe logs each new IOSurface ID once. Frame 120 of the original
reader gave the same allocations in all three processes. These are MiB.

| Owner | Allocation | How I counted it |
|---|---:|---|
| Layer drawables | 22.98 | Two IOSurfaces of 12,049,408 bytes each, including padding |
| Mono glyph atlas | 1.03 | 1,081,344 bytes |
| Color glyph atlas | 0 | No color glyphs here |
| Icon atlas | 1.02 | 1,064,960 bytes |
| Instance buffers | 0.13 | 135,168 bytes across the seven buffer types |
| Glyph and icon staging | 0 | The frame had no new uploads |
| Remaining live device allocations | 1.17 | Difference against the Metal device total |
| Metal device total | 26.33 | 27,607,040 bytes |

The two drawables are the layer surfaces. Counting them again would
double the cost. Each requires at least 1,800 × 1,640 × 4 bytes, or
11.26 MiB. The graphics footprint that macOS charges is a separate
measure. It reached 117.30 MiB when the worker cleared the first atlas,
before the window attached, and 203.89 MiB during scrolling.

I ran the following control three times in a 2 GB, 40 second queue slot
at load 8.02, 6.38, 6.64. It has no AppKit, window, layer, font or app code.

```sh
clang -O2 -Wall -Werror -fobjc-arc -framework Metal -framework Foundation app/proof/metal_cost.m -o build/metal_cost
for i in 1 2 3; do build/metal_cost; done
```

| Stage | Graphics footprint in MiB | Live Metal allocations in MiB |
|---|---:|---:|
| Device | 0.016 | 0.078 |
| Queue | 0.078 | 0.453 |
| One pixel, encoded | 0.672 | 0.906 |
| One pixel, GPU clear finished | 115.656 | 0.906 |
| One pixel, buffer copy finished | 211.734 | 0.906 |
| Window size texture, GPU clear finished | 225.344 | 12.812 |
| Idle after 2.2 seconds | 3.125 | 0.906 |

The clear and copy each trigger a large transient graphics charge.
The control isolates the commands. It cannot name the driver's internal
allocations or assign the control's exact deltas to the app. The one pixel
clear alone leaves 4.34 MiB under 120. Even the file spans 4.77 MiB.
The target looks out of reach for this Metal path on this Mac. The
drawables alone would fit. Other rendering paths remain untested.

In c5af077, when all frame slots are idle, the CPU writes mono glyphs and
icons into shared textures. A busy GPU, private texture, color glyph,
atlas clear or growth keeps the ordered copy path. I ran the reader at
load 6.11, 6.04, 6.68 before and 6.82, 6.26, 6.58 after the change.

| 5 MB case | 1 | 2 | 3 |
|---|---:|---:|---:|
| Before, scrolling MiB | 266.34 | 267.42 | 267.28 |
| After, scrolling MiB | 183.33 | 183.06 | 183.27 |
| After, graphics MiB | 119.78 | 119.78 | 119.78 |
| Before, rest MiB | 68.09 | 69.14 | 69.06 |
| After, rest MiB | 69.22 | 68.91 | 69.11 |
| Before, p95 ms | 4.85 | 4.54 | 4.52 |
| After, p95 ms | 7.56 | 4.54 | 4.65 |
| After, late frames | 4 | 0 | 0 |

No requests were late before. The app reported no drops. The change
saved about 84 MiB when scrolling. It missed both memory goals. The
four shared atlas pictures in atlases.py matched fresh renders exactly.
The Metal file grew by 22 lines. The resource trace and independent
control contain 24 and 57 lines of Objective C.

I tried larger parser pieces in an isolated build at load 4.88, 5.70,
6.45. Two runs with 524,288 byte pieces rested at 68.95 and 69.17 MiB.
A request for malloc to release spare pages returned zero. Serial parsing
in two runs at load 6.86, 6.07, 6.53 took 66.31 and 66.88 MiB at rest.
I kept the parallel parser. The first temporary driver failed to import
instrument. Setting PYTHONPATH to app/proof fixed the driver.

## Startup stages

These are cumulative milliseconds in the same three c5af077 runs with
spikes/page/sample.md. The clock starts in run. The app reads in parallel
with window setup. The fence excludes physical presentation.

| Stage | 1 | 2 | 3 |
|---|---:|---:|---:|
| Font metrics | 9.1 | 6.7 | 5.6 |
| Enter AppKit | 9.2 | 6.7 | 5.7 |
| Read | 9.5 | 6.9 | 5.8 |
| Index | 9.6 | 6.9 | 5.9 |
| Parse | 9.9 | 7.0 | 5.9 |
| Block estimates and count | 10.0 | 7.0 | 5.9 |
| Metal ready | 20.3 | 14.3 | 13.3 |
| Window created | 144.4 | 95.4 | 86.3 |
| Attached | 150.4 | 99.9 | 90.7 |
| Visible layout starts | 154.6 | 103.1 | 93.5 |
| Metal submission starts | 169.4 | 107.6 | 97.5 |
| Submission returns | 213.1 | 121.0 | 110.2 |
| Readable frame fence | 229.12 | 132.70 | 121.10 |

A separate trial prepared the glyph, color and icon pipelines on the
Metal worker. At load 5.88, 6.26, 6.56, three starts took 163.43, 158.38
and 120.47 ms. The three scrolling runs used 182.56, 183.03 and 182.67
MiB and had 9, 0 and 0 late frames. I dropped the pipeline change.
The earlier bare window median of 94.8 ms was a separate experiment.

## Tabs, Find and keyboard access

I ran `tools/when-free python3 -B app/proof/commands.py` in the Mac queue
on the M4 Pro. The first paced run used 4 GB and 120 seconds at load
7.79, 6.63, 6.63. The second used the final reader in a 4 GB, 265 second
job at load 15.70, 11.15, 9.18. Each process switched between two open
100,000 character ASCII notes 20 times. The third note was 5,000,000
bytes. Three literal queries for `cabin` alternated with three patterns
for `c.b.n`. The first match starts at byte 18. The probe checks that
the page contains a visible current-match highlight. It lets the count
finish between queries. These runs say nothing about a match near EOF.

| Run and action | Median submission ms | Median fence ms | Maximum fence ms |
|---|---:|---:|---:|
| First, tab | 3.06 | 3.29 | 7.98 |
| First, literal | 0.55 | 1.34 | 1.71 |
| First, pattern | 0.62 | 1.16 | 2.03 |
| Final, tab | 1.88 | 4.29 | 12.45 |
| Final, literal | 1.10 | 3.50 | 4.99 |
| Final, pattern | 0.73 | 1.75 | 2.36 |

The timer starts at native tab selection or the query change and ends
after submission or at GPU completion. No physical display timestamp
was available. In the final run 19 switches met 8 ms. Pattern search
met 10 ms. Literal search missed 1 ms. The first pass now reads about
4 KB before submitting a frame. Earlier trials issued searches back to
back without waiting for the previous count. Their times include contention
for the next drawable and cannot establish the size of the improvement.

The program walked 105 visible menu leaves. It found 56 shortcuts, 39
exact palette matches and three recent paths. Seven depended on menu
navigation alone. These were About, Show All, Clear Menu, Zoom and the
three window names. The palette test uses reader and editor states with
contextual options enabled. It verifies the first filtered row for each
name. The walk does not execute all commands, prove keyboard focus or
detect every shortcut collision. Keyboard coverage remains open.

## Final 20 starts

I ran the following on 25f34da on the M4 Pro in the same final queue
slot as commands.py. Load was 14.44, 11.02, 9.16 at build time. The
one-minute load ranged between 10.64 and 12.99 during the starts.

```sh
READER_STARTS=20 READER_RESOURCES=1 tools/when-free python3 -B app/proof/measure.py
```

Cumulative milliseconds for spikes/page/sample.md follow. Each row
summarizes its own distribution. The app reads and prepares Metal in
parallel with AppKit. Two starts beat 120 ms.

| Stage | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Font metrics | 5.63 | 6.83 | 17.91 |
| Enter AppKit | 5.66 | 6.86 | 17.94 |
| Read | 5.75 | 7.08 | 18.07 |
| Text index | 5.78 | 7.12 | 18.11 |
| Markdown parsed | 5.88 | 7.26 | 18.24 |
| Block estimates and count | 5.92 | 7.40 | 18.29 |
| Metal ready | 12.72 | 15.04 | 34.14 |
| Window created | 79.98 | 107.82 | 164.42 |
| Attached | 84.04 | 115.67 | 182.81 |
| Visible layout starts | 86.77 | 118.84 | 185.97 |
| Metal submission starts | 90.66 | 123.36 | 190.91 |
| Submission returns | 103.18 | 139.85 | 219.91 |
| Readable frame fence | 114.31 | 152.68 | 237.04 |

The 5 MB file used the same two drawables and frame 120 allocations as
the owner table above. No display timestamps came back.

| Measurement | 1 | 2 | 3 |
|---|---:|---:|---:|
| One-minute load | 11.52 | 10.83 | 10.53 |
| First readable frame ms | 4.46 | 4.30 | 5.12 |
| Full file ms | 15.09 | 18.46 | 14.46 |
| Scrolling MiB | 183.11 | 183.31 | 182.97 |
| Graphics during scroll MiB | 119.78 | 119.78 | 119.78 |
| Rest MiB | 69.00 | 69.16 | 68.86 |
| Graphics at rest MiB | 5.42 | 5.42 | 5.42 |
| Scroll p95 ms | 5.27 | 6.96 | 5.13 |
| Late requests out of 120 | 1 | 3 | 0 |

The 50 MB preview took 4.34, 4.13 and 4.56 ms at one-minute loads of
10.40, 9.73 and 10.63. Neither file has a 20-open sample. The high
load and missing presentation timestamps limit comparisons with earlier
measurements.

## Paired launch and hidden tab costs

I used an M4 Pro and the 900 by 820 point inactive window. Run these
from blood in mac-slot with 4 GB, each window proof through when-free.
The measurements use a disposable profile and the same locked instrument
folder. The paired test adds 24 lines of native measurement code from
app/proof/tab_cost.inc. The native change in shell_mac.m adds four net
lines. It replaces a layer and keeps the view.

```sh
READER_PAIRED=1 tools/when-free python3 -B app/proof/measure.py
READER_PAIRED=1 READER_LAYER_TRIAL=1 tools/when-free python3 -B app/proof/measure.py
tools/when-free python3 -B app/proof/commands.py
```

### Start

On 920969b I alternated the order of a bare Metal window and the reader
for 20 pairs, with spikes/page/sample.md. Load was 16.35, 16.65, 13.46
at entry and 22.03 to 23.55 on the one-minute reading during the pairs.
The timer starts inside each process. The bare window clears the drawable.
The reader ends at the GPU fence for a frame containing text. Neither
time includes process loading or a physical display measurement.

| Median in ms | Bare | Reader |
|---|---:|---:|
| Through construction of NSWindow | 111.05 | 116.58 |
| Through first GPU completion | 129.55 | 174.13 |

The median of the paired differences at the fence was 46.93 ms.
No reader trial met 120 ms. Inside the reader I measured 7.54 ms before
entering the AppKit initialization path, 82.16 ms in setup preceding
window construction, 24.82 ms in the actual NSWindow initializer and
56.76 ms between its return and first GPU completion. These are separate
medians. Setup includes our renderer preparation alongside AppKit. Calling
the whole interval window construction overstates its cost. The bare
window alone was 9.55 ms over the goal in this run.

### Memory

One and ten tabs alternated three times at one-minute loads of 14.08
to 21.97. The same sample was copied to ten distinct paths. I waited
2.2 seconds after settling the last tab and checked that no text client
was active or paused. The median went from 46.89 to 181.27 MiB, about
14.93 MiB per extra tab. The graphics ledger read 5.94 MiB throughout.
Discarding nine hidden page layouts in the probe saved 0.25, 0.24 and
0.29 MiB after another 2.2 seconds. This was too small to keep.

Nine of the ten layers already reported 1 by 1 pixel. Device allocations
still grew from 15,958,016 to 124,485,632 bytes. The difference divided
by nine is 11.5 MiB per layer, close to one 1800 by 1640 pixel BGRA
drawable at 11.26 MiB. Device allocations and the process ledger overlap.
They cannot be added. The remaining cost includes AppKit windows,
document and page storage. I did not isolate every allocation.

In a second instrumented build I changed only whether a hidden view
keeps its old layer. Three pairs reversed order on alternate trials.
Starting load was 15.43, 16.49, 13.88, with one-minute loads from 12.08
to 14.28. Each run made 20 switches among the ten tabs. The check verifies
the selected host, visible words and GPU completion. A person still needs
to check for flashes, resize artifacts and physical display latency.

| Layer policy | Ten tabs at rest in MiB | Median switch in ms | p95 in ms | Under 8 ms |
|---|---|---:|---:|---:|
| Resize | 185.17, 181.03, 180.11 | 3.68 | 7.04 | 59/60 |
| Replace | 77.17, 77.05, 77.20 | 3.86 | 7.37 | 57/60 |

Replacement reduced device allocations to 15,958,016 bytes. Median
process footprint fell 103.86 MiB. One individual 20-switch trial had
p95 8.61 ms. The pooled p95 met the goal. The app keeps page layouts,
text, undo history and journals. A hidden view gets a fresh backing
layer. On return the renderer binds it before synchronous presentation.

The 5 MB generated file in measure.py used 69.19, 69.47 and 69.22 MiB
at rest. Even removing the entire 5.42 MiB graphics ledger from the
median leaves 63.80 MiB, 3.80 above a 60 MiB target. This is the
single-window case. The hidden layer change does not address it.

### Commands

At load 15.76, 16.65, 13.84 the commands probe on 920969b took
4.39 ms median on 20 switches between 100,000-character notes, with
19 under 8 ms. Three literal searches for cabin in the generated 5 MB
file alternated with three regular expressions. The first match was at
byte 18. Literal submission took 1.26 ms median, GPU completion 3.01 ms.
The fastest completion was 1.62 ms, 0.62 over the goal. The median
interval after submission alone was 2.52 ms. Patterns took 3.36 ms
median at the fence. The menu walk counted 58 shortcuts, 40 palette
matches, three recent paths and seven menu-only actions.

### Final layer and command checks on caa6ea0

The same layer trial at load 9.58, 11.83, 12.48 gave the following
results in three more alternating pairs. The ten tabs used the sample
file again. The one-minute readings ranged from 9.47 to 10.19.

| Policy | Ten tabs at rest in MiB | Median switch in ms | p95 in ms | Under 8 ms |
|---|---|---:|---:|---:|
| Resize | 183.95, 180.58, 179.89 | 3.54 | 5.68 | 60/60 |
| Replace | 76.36, 76.11, 76.30 | 3.17 | 5.31 | 59/60 |

The slowest switch with replacement took 15.15 ms. An 8 ms deadline
on every switch is still open. The device allocation totals repeated.
The memory saving was 104.28 MiB at the median.

The commands probe at load 8.65, 10.81, 11.98 recorded 20 switches
between 100,000-character notes. GPU completion was 2.69 ms median,
7.42 ms p95 and 11.14 ms maximum. Nineteen met 8 ms. The same six
alternating searches took 2.36 ms median literal and 2.56 ms median
pattern. Literal submission took 0.47 ms median. Its median wait
after submission was 1.89 ms. No physical display time is available.
These separate runs do not attribute a speed difference to the patch.
