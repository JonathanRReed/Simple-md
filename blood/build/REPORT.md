# Mac drawing

I chose the CPU as the default. In two seconds it finished 800 frames
at 5K and 755 at 6K. Metal finished 342 and 264. At 6K the CPU used
about three times as much processor time per frame. Use
`SIMPLEMD_BLOOD_DRAW=metal` to select Metal.

The tradeoff is clearest at launch. Across 20 alternating rounds,
readable text took 139.07 ms at the median, up from 131.55. The p95
went from 146.67 to 161.27 ms. Early peak memory fell from 152.49 to
29.99 MiB. The guard declined the four-second samples twice. A single
pixel already costs Metal 115.66 MiB in transient graphics memory.
The color glyph change saved about 85 MiB in the separate emoji trial.

The 10 KiB typing trial still missed 2 ms at p95. It moved from 2.36
to 2.13 ms. The 10 MiB paragraph moved from 2.003 to 1.42 ms.
I couldn't reproduce 15 ms before drawing on the starting branch.
The final typing repeat and packaged editor rerun were blocked twice.

The earlier size-optimized trial switched 2,000 times among 30 notes,
opened and closed 500 tabs and scrolled offscreen for ten minutes.
Footprint fell from 36.02 to 29.72 MiB.
The machine got busy during this run. The live allocation count held
steady during scrolling. I haven't explained the extra allocations
after opening and closing tabs.

The package shrank from 5.76 to 4.92 MB. I compared the packaged
versions at 2x in both appearances. The largest channel difference
was one level. The starting version is on the left.

![Light and dark pages before and after](appearance.png)

I ran the default window suite on both paths before changing the
default. The window proof expected New to open another window.
New now adds a tab. I checked all six tab counts.
That proof passed on both paths. Metal passed the MDX check on retry.
The final CPU window verified the sRGB tag, idle display link,
first active tick request, pause and unchanged toolbar selections.
The full suite did not run again on the final package.

The source check and all six paint tests passed. The Mac changes
span seven native files, 93 lines added and 40 removed. They cover
renderer choice, photo movement, surface metadata, row order, color
glyphs, the display link and toolbar updates. I also changed the Mac
build flag, the window assertion and the drawing proofs. No changes
to feature status, SAVE, WATCH or LOCK. I didn't test a physical
5K or 6K display, a monitor swap, actual scanout or system energy.

[Measurements and commands](../pkg/paint/NUMBERS.md)
