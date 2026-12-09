# Performance gate harness

Milestone 0. Extend the existing driver (`app/src/main/driver.ts`), `app/test/performance.test.ts`, `app/bench.ts` and `app/scripts/verify-smoke.ts`. Do not add a second automation framework.

## Command

`bun run perf:gate` runs every gate on the local machine and writes a JSON receipt. The PR description links that receipt.

The receipt records: revision, dirty patch hash, lockfile hash, dist and ASAR hashes, Electron and Node versions, host model, macOS build, power source, thermal state, display refresh rate, load average, the cache state of each run, every sample, and every failure.

Run `bun scripts/perf-scorecard.ts --check` from `app/` for the headless scorecard and stream checks. The script compares operation counts with the recorded main revision. It reports the source payload size of a single ASCII edit, the marked line in a sample rewrite, distinct CSS values, block references read during appends, stream parses, and KaTeX font bytes. Measure desktop timing and chrome contrast in the app. Crash recovery, release installation and the audit count need their own checks.

### Open CPU receipts

On macOS, the gate samples the app process tree at the resident open barrier and when the parent receives first-readable. Cold samples start at process launch. The receipt includes CPU milliseconds and, on Apple Silicon when the kernel supplies them, retired instructions. Processes that disappear between resident samples invalidate the CPU measurement. The cold sample includes the processes still alive at first-readable. The Rust CLI runs outside the app tree. Work between the marker and its receipt can enter the sample.

Each open state and fixture has wall, CPU and instruction p95 and coefficient of variation. After a matched full-sample run, pass `--cpu-baseline=/path/to/receipt.json` to add relative CPU gates. A candidate may use up to 3% more work at p95. The gate uses retired instructions when both receipts have complete counters. It uses CPU time when instruction counters are unavailable. Wall thresholds still apply. Compare the same host, runtime, fixtures, switches and cache states. Older receipts without CPU data need a new baseline.

## Fixtures

Commit fixtures with their source digests: small README, medium (about 90 KB), huge (about 2 MB), 20 MB ceiling, math-heavy, diagram-heavy, many code fences, long lines, Unicode and astral characters, CRLF, mixed line endings, BOM, and MDX (copied from a blog post with permission).

## Named states

Measure each state separately and never mix them:

- process cold with a fresh profile
- process cold with a reused profile
- resident visible
- resident hidden (tray), after a one-second dwell before the external start. The prior hide and native window-ordering transition must finish before measuring a resident open. Use `--hidden-dwell-ms=30` to reproduce the separate rapid hide/reopen diagnostic. The receipt records the dwell, and no latency is subtracted after the external start
- resident closed, after Command-W closes every tab, confirms the last window is hidden with an empty layout, and dwells for one second. Reopen through the same renderer and include this state in the normal-file warm gate
- resident with a new file (cache miss)
- an A to B to A revisit

Control each of these explicitly: main and worker compile caches, the disk render cache, the Shiki language cache, and retained DOM.

## Markers

Time from a monotonic clock started outside Electron. Record:

- file-open arrival
- read and hash
- worker queue, parse, highlight and serialize
- renderer receive and mount
- **first readable** requires document text in the viewport after two animation frames. Highlighting and diagrams can finish later. Empty notes still report document ready.
- fully highlighted
- diagrams ready
- ready for input

A wrong-file or failed render fails the run. Screenshots and text assertions happen outside the timed region.

## Gates

| Gate | Statistic |
| --- | --- |
| Warm open to first readable, normal files | p95 of at least 20 samples < 150 ms |
| First screen readable, files up to 20 MB | p95 of at least 20 samples < 200 ms. Files over 20 MB have no rendering gate; accepted files can still open in Read. Entering Live editing above 250,000 characters switches to Source. |
| Cold launch to first readable | p95 of at least 20 samples < 800 ms |
| Switch to an already-open 100k-character tab | Read and Live measured separately, p95 < 50 ms each |
| Typing, 100k-character document, one pane and two visible panes | Event Timing API `duration` (input to next paint) for keydown and beforeinput at the top, middle and end of the file, in live, source and side-by-side modes. Gate: conservative p95 editor excess over a matched empty-textarea control is at most one display frame plus 8 ms, from at least 40 trusted keys per case. Unreported sub-16 ms events count as under 16 ms. Raw values stay in the receipt. |
| Memory, five medium tabs | `(fiveTabMB - oneDocMB) / 4 <= 25` MB per extra document, using the same settling rule as one-document memory. |
| Memory, one document, settled | max(stable window median, final total) of physical footprint summed over every app process < 200 MB (decimal). Summed RSS is recorded beside it but is not a gate. Windows uses private working set. |

Memory uses the medium fixture in Live mode. After five seconds, record 30 observations at one-second intervals. Gate the most recent five consecutive observations in which the process IDs stay fixed and each process spans at most 2 MB. The window must end within the last five observations and have the same process ID set as the final observation. Gate the maximum of its median total and the final total. The driver allows 120 seconds for the complete memory run. If the gate cannot settle, the receipt keeps the last observed footprint and reports missing samples, process churn or memory movement. The gate requires a complete set of samples and a stable window. Apply the same rule to five medium tabs and require `(fiveTabMB - oneDocMB) / 4 <= 25` MB per extra document. Keep every observation in the receipt, including transient GPU allocations. Do not force garbage collection or choose the lowest samples.

Typing runs also cover burst input, selection movement, backspace, undo, paste and IME composition, and they verify the final saved bytes.

### Typing CPU receipt

The typing gate measures input to paint with an 8 ms resolution, and `typing-100k.md` is 25 plain paragraphs. Neither can show editor work that grows with the amount of Markdown syntax. `bun scripts/perf-typing-cpu.ts` (from `app/`) fills that gap without a GUI. It types into `typing-100k.md` and into a README-shaped 100k document (`typingDenseFixture()` in `scripts/perf-fixtures.ts`: a heading, emphasis, code, a link, bold, a footnote and a list in every section) at the top, middle and end, and writes `.audit/typing-cpu.json`.

For each case it records, in microseconds per typed character, the median and p95 of three state pipelines interleaved in one process: CodeMirror with Markdown and history only (the floor), the fields every mode has, and Live. It also records two counts that do not depend on machine load: the syntax nodes Live enters per key, and whole-document tree walks per key. This receipt is a diagnostic. It is not a gate, and the dense fixture is not part of `perfFixtures()`, so no existing gate changes.

## Diagnostics

The receipt also has a `diagnostics` record. No gate reads it, and it changes no gate.

- `coldStages`: for each cold launch, the app's own markers on the main process clock. `launch-prefetch` and the first `worker-dispatch` should come before `window-created`. `rendererIdleWaitMs` is the time from the renderer's ready call to the arrival of the document. `fullyHighlightedMs` is when the highlighted render was complete. `editorPreloadAfterReadableMs` is never negative.
- `highlighterMemory`: physical footprint by process in Read mode for a document with no code, the fences fixture, and a document with ten fenced languages. The memory gate opens a document with no code in Live mode, so it never loads the highlighter. Run it alone with `--only=highlight-memory`.
- `idleHidden`: wakeups per second and CPU of each process over 30 seconds with the window hidden in the tray. Run it alone with `--only=idle`.

## Where gates run

- Set `SMD_MAX_GUI_LOAD=12` to admit each performance Electron process only when macOS reports a lower one-minute load. Smoke and CLI runs accept the same opt-in guard, using `20`. It reads `sysctl -n vm.loadavg` and waits 60 seconds between checks while the host exceeds the limit. Admission happens before the timed region.
- Absolute gates run on the owner's MacBook. Never register that machine as a self-hosted runner on this public repository.
- Hosted macOS CI compiles the harness and runs its protocol, fixture and statistics tests with continue-on-error. It measures neither relative performance nor absolute gates and does not block merges on performance.
- Until the end of milestone 3, a PR must not regress any gate. From then on, the gates block merges.
- Milestone 0 measures the real app's physical footprint, and the owner reconfirms the 200 MB target before it becomes blocking.

## Head-to-head (v1.0)

Use one external method for every app: high-frame-rate screen capture from launch or open to visible text, on three named fixtures, for SimpleMD, QLMarkdown, Typora, Obsidian and the VS Code preview. Record results; the owner judges them.

Source: `.audit/research/b1-performance.md`, "CI perf-gate harness design" (local only).
