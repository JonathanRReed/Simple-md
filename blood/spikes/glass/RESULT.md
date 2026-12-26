# What a bare Mac window costs

Two small Objective-C programs without Blood, to find the floor. M4 Pro, macOS 27.4, 120 Hz, load 10 to 12, run directly and not through the queue. Build: `clang -O2 -fobjc-arc FILE.m -framework AppKit -framework Metal -framework QuartzCore`.

**Memory comes back.** `start.m m`: 14 MB before the first GPU command, 142 to 150 MB right after it, **34 MB one second later**. The graphics driver takes 117 MB and returns it when idle. `../host/RESULT.md` sampled 150 ms after the first frame, at the peak. While frames keep coming it stays near 153 MB; 1.5 s after the last one it is 39 MB. The same window drawn by the processor (`start.m c`) takes 20 MB.

**Start.** The GPU finished the first frame 105 to 107 ms after `main` began, 59 ms of it inside `NSApplication`. The first frame never gets a shown-at time from macOS, so `../host` waited for a second one and its 208 ms is too high. The true time to a visible window lies between the two.

**Key to screen.** `latency.m`, 100 irregular draws per run, two runs, from the request to `presentedTime`:

| Layer settings | Median ms | p95 ms |
| --- | --- | --- |
| as in `ui`: display sync on, 3 drawables | 20.8 / 21.4 | 25.0 / 25.1 |
| sync on, 2 drawables | 20.8 / 21.6 | 25.0 / 25.1 |
| sync off, 3 drawables | 3.8 / 3.6 | 21.5 / 16.4 |
| **sync off, 2 drawables** | **3.9 / 5.4** | **5.9 / 6.2** |
| with a Core Animation transaction | 20.8 / 20.8 | 24.9 / 25.0 |

**Not proven:** with sync off, `presentedTime` may be the moment the frame reaches the compositor and not the moment it lights up. Nothing inside the Mac can tell us without screen recording. The proof is a 240 frames per second phone video of the key and the screen, both settings, 20 keys each. Also check for processor use, tearing and full screen before we rely on it.
