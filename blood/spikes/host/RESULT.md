# One line in a Mac window

The AppKit and Metal comparison already costs 231.5 MiB. The Blood window
costs 252.7 MiB. The largest charge in both belongs to the graphics driver.
Trimming the document or the layout buffers cannot get this renderer under
60 MB on this Mac.

## Memory

Apple M4 Pro, macOS 27.4 build 26D5036g, 26 December 2026. Both apps draw
one 19 pt line in 760 by 1000 points at 2x. The floor uses Objective-C,
AppKit, CoreText and a Metal clear plus a blit. The Blood app uses
ui.app.Runner. Both use the same presentation observer. Before uses the
pinned runner. After includes the idle patch in c350543.

Each row gives the median of three fresh processes in MiB. We sampled
TASK_VM_INFO after synchronous offscreen drawing or 150 ms after the first
live drawable callback. RSS and footprint overlap. The page spike measured
peak footprint and did more work, including image uploads and scrolling.

| Host | Headless footprint | RSS | Live footprint | RSS | Live peak at sample |
|---|---:|---:|---:|---:|---:|
| Before | 228.1 | 19.9 | 252.7 | 81.9 | 252.7 |
| After | 228.3 | 20.0 | 252.9 | 82.2 | 253.0 |
| Floor | 220.0 | 16.6 | 231.5 | 73.8 | 231.5 |

One footprint sample per column, rounded MiB. The remainder includes
other malloc zones, application data, page tables and system frameworks.

| Charge | Blood headless | Blood live | Floor headless | Floor live |
|---|---:|---:|---:|---:|
| Unmapped graphics | 198 | 198 | 194 | 193 |
| IOAccelerator graphics | 16 | 3.8 | 15 | 3.3 |
| IOSurface | 0 | 22 | 0 | 12 |
| Malloc Small | 6.6 | 15 | 4.4 | 12 |
| Dirty stacks | 0.23 | 0.48 | 0.20 | 0.38 |

We ran vmmap -summary and heap on separate launches. Two live IOSurfaces
accounted for 22.2 MiB in Blood. The layer allows three drawables. Only
496 KiB of 11.7 MiB of stacks were dirty. Live heap allocations totaled
13.6 MiB in Blood and 7.1 MiB at the floor. Ten NSCTFont objects took
6,400 bytes in Blood. This excludes shared font data and caches.
The headless heap totaled 8.6 MiB, including a 1.74 MiB UiMetal struct.
That bounds all preallocated Blood vectors together. Heap cannot identify
individual vectors without allocation tracing.

Metal reported 17.3 MiB of live resources in Blood. The drawable took
11.72 MiB, the glyph atlas 4.13 MiB and the active glyph staging, glyph,
quad and clip buffers 0.30 MiB. The offscreen target took 12.13 MiB.
These figures overlap the OS charges. The driver does not expose the
contents of the 198 MiB bucket here.

A separate process with no AppKit, fonts or Blood isolated the first GPU
submission. One run each, MiB of footprint. Restricting the command queue
to three buffers did not help. Even a blit alone exceeded the target.

| Operation | Device | Queue | Texture | Encoded | Completed |
|---|---:|---:|---:|---:|---:|
| Clear, default queue | 4.0 | 4.3 | 4.3 | 6.9 | 138.5 |
| Clear, queue of three | 3.9 | 4.3 | 4.3 | 7.1 | 138.6 |
| Blit, queue of three | 4.0 | 4.3 | 4.3 | 6.5 | 110.9 |

## Cold process starts

Twenty launches each, interleaved, warm OS caches. Every first drawable
reported zero in addPresentedHandler. The driver posts an in-process Home
event to draw the other line and waits for a positive presentedTime.
This measures the first confirmed frame including that retry. It cannot
tell when an unreported frame became visible. No launch finished under
120 ms.

| Phase, median ms | Before | After | Floor |
|---|---:|---:|---:|
| Before exec to constructor, including dyld | 5.22 | 5.36 | 4.53 |
| Constructor to app entry | 0.10 | 0.10 | 0.09 |
| AppKit launch | 78.39 | 77.97 | 78.42 |
| Window and view setup | 26.84 | 26.47 | 26.15 |
| Metal device and queue | 0.56 | 0.56 | 0.66 |
| Library and pipelines | 1.60 | 1.59 | 0 |
| Font creation | 0.06 | 0.06 | 0.08 |
| Show and activate | 8.07 | 9.18 | 16.49 |
| First frame and other work | 116.09 | 115.25 | 78.82 |
| Total | 237.59 | 239.42 | 208.29 |
| Total p95 | 249.14 | 256.62 | 221.18 |

The launcher reads CACurrentMediaTime just before formatting the timestamp
and calling exec. The constructor includes loader work and earlier initializers.
The residual includes layout, shaping, submission, retry and compositor wait.
Each phase has its own median.

## Idle

The Mac shell checks all live inboxes before waiting on NSApp. Patch
c350543 removes the 16 ms cap for that shared queue. Headless and other
hosts retain the fallback. The ordinary 60 s idle timeout remains.

| Window count | Before returns / interrupt wakes | After | Floor |
|---|---:|---:|---:|
| One | 0 / 21 | 0 / 21 | 0 / 25 |
| Two | 60 / 89 | 0 / 23 | Untested |

One sample each, 1.00 to 1.05 s after 350 ms settling. Each build also
processed three Home events addressed to window two. The loop stopped
polling. TASK_POWER_INFO still counts process wakes, including system
work and the measurement timer. This short test cannot certify zero wakes
over the scoreboard's 60 seconds.

## Home key to confirmed presentation

The driver creates a Home key event and alternates the line between
"Frame A" and "Frame B". The observer checks the encoded text before
attaching a handler to the corresponding drawable. The floor draws the
same line through CoreText. The clock starts at event creation and ends
at presentedTime. This excludes physical input and panel response.

Each row has two runs of 100 keys. The driver waits for each presentation,
then delays the next event by 1 to 11.4 ms. This tests isolated keys at
irregular phases. It does not exercise a backlog. The delay for the tick
variant comes before posting the event to AppKit. Immediate posting lets
the normal runner draw as soon as it handles the key. Only the layer's
drawable limit changes. Blood retains its three frame slots.

| Build | Drawables | Post | Keep 120 Hz | Median ms | p95 ms | Within 8.33 ms |
|---|---:|---|---|---:|---:|---:|
| Before | 3 | Now | No | 21.47 | 25.37 | 0/200 |
| Before | 3 | Now | Yes | 21.66 | 25.27 | 0/200 |
| Before | 3 | Tick | No | 29.29 | 33.30 | 0/200 |
| Before | 3 | Tick | Yes | 29.48 | 33.29 | 0/200 |
| Before | 2 | Now | No | 21.50 | 24.97 | 0/200 |
| Before | 2 | Now | Yes | 21.52 | 24.99 | 0/200 |
| Before | 2 | Tick | No | 29.32 | 33.29 | 0/200 |
| Before | 2 | Tick | Yes | 29.68 | 33.28 | 0/200 |
| After | 3 | Now | No | 21.54 | 24.97 | 0/200 |
| Floor | 3 | Now | No | 21.56 | 25.25 | 0/200 |

The screen reported a 120 Hz maximum. The held CADisplayLink requested
120 Hz through one second after the last key. Between 348 and 444 target
intervals per held run matched 8.33 ms within 0.6 ms. With no hold we
did not force or verify continuous refresh. The shortest latency across
all runs was 12.48 ms, so no key reached the next nominal 120 Hz refresh.
The OS did not report the first refresh the compositor would accept for
each event. The 99% first eligible refresh target remains unverified.
Waiting for a tick cost about 8 ms. Keep immediate posting and three
drawables. The held link added callbacks without a median benefit.

## Where to stop

* Memory needs a separate CoreGraphics and CoreText drawing path that
  never opens Metal. Estimate 400 to 800 lines for text, rectangles and
  clipping alone. Compare it with this floor before adding image support.
* Startup needs a way to show the first submitted frame reliably. Estimate
  100 to 200 lines to coordinate reveal with layer attachment and test
  hidden, occluded and resized windows. AppKit and window setup alone
  took about 105 ms at the floor. Deferring them would change what the
  test calls a usable window.
* Before changing scheduling, measure compositor deadlines in a separate
  CAMetalDisplayLink experiment. Estimate 150 to 300 lines to associate
  target times with submissions and handle missed frames. No change here
  to input, menus, VoiceOver, pipeline creation or drawable defaults.

## Reproduce

Run in blood/spikes/host. The scripts instrument disposable copies.
The baseline uses the two runner files from f4ad0b2. The rest of the
renderer is identical across runs. The native measurement code totals
330 lines including the floor, the launcher, headers and driver controls.

```sh
../../tools/light ./both.sh
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 2 --limit 135 -- python3 -u measure.py results
python3 summary.py build/results/samples
```

The measurement job took about two minutes for 60 launches, 2,000 timed
keys, memory inspection and idle tests. One-minute load ranged from
9.90 to 14.40. [Samples](samples.txt) includes the load before each
section and after each key variant. It omits invalid timestamps from
the memory and idle runs. [Memory excerpts](memory.txt) show the three
inspection tools. The first attempt timed out running all three on one
window. Each now gets a fresh process.

## Copy checks

The first commit, f4ad0b2, contains unchanged files from Blood f3fc22cb.
[Patch notes](../../pkg/ui/PATCHES.md) list the Mac dependency changes,
the guide example removal and the idle patch. The original and patched
runner both passed the menus geometry checks at 1x and 2x. Both 2x
headless PNGs matched the original menus fixture byte for byte.

Run these commands in blood. The workspace lock is generated locally.
Each test batch creates its own workspace and restores the source files
that the upstream cross-platform comparisons read.

```sh
./bloodw pkg lock
./bloodw check pkg/ui/ spikes/host/app
# Use N = 0 through 5, one batch per job.
~/.local/bin/mac-slot run --project Simple-md-Blood --gb 8 --limit 200 -- ./spikes/host/test.sh "$N"
```

The source check passed. The six selections ran 231, 325, 316, 222,
283 and 127 cases. The first four ran in the working tree. The compiler
also refused one stale filename for the removed guide, which had no test
cases. Eleven cases depended on upstream fixtures. All eleven passed
when we reran their eight files in the disposable workspace, 180 of 180.
The last two selections ran there too. One-minute loads ranged from 8.96
to 19.92. The initial combined jobs exceeded their memory limits at
5 and 8 GB. A later 6 GB job stopped after four selections. The two
remaining selections and fixture rerun completed in a 10 GB job.

One failure remains across 1,504 selected cases. The offline shader check
at mac_smoke_tests.blood line 61 returned 72. Command Line Tools could
not find metal. Xcode's launcher reported the Metal Toolchain missing.
We installed nothing. The embedded library check, source reload, native
Metal smoke tests and the runner regression passed.
