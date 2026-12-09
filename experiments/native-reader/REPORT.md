# Native Markdown reader trial

Stop work on replacing the SimpleMD reader with this AppKit implementation. The 488 KB bundle and small-file footprint make a case for a separate lightweight reader. At 20 MB, styling the whole document puts hundreds of milliseconds of work ahead of the first viewport, and full layout took over 17 seconds. A replacement needs incremental layout and another renderer to maintain.

## Measurements

Apple M4 Pro, 24 GiB RAM, macOS 27.3 (26C5056a), Swift 6.4.2 and Command Line Tools. The release executable ran at nice 19. The experiment was built on integration commit `8e45bbf`. The one-minute host load was 25.4 at the start and 19.5 at the end, so treat the wall times as busy-host diagnostics.

The script used the bytes and hashes from [SimpleMD's fixture generator](../../app/scripts/perf-fixtures.ts). Each row has 20 new processes with shared OS caches. The timer starts before spawn and stops when the parent receives the marker after TextKit draws an 820 × 620 offscreen bitmap. Each sample checked for ink in the bitmap and for rendered text close to the input length. The footprint uses macOS physical bytes for the reader process at the bitmap checkpoint. The forced full-layout column comes from one extra process per fixture.

| Fixture | Bytes | Start to bitmap median / p95 | Bitmap checkpoint / lifetime peak footprint, p95 | Forced full layout after bitmap | Footprint after full layout |
| --- | ---: | ---: | ---: | ---: | ---: |
| Small README | 165 | 127 / 219 ms | 10.6 / 10.6 MB | 0.4 ms | 9.5 MB |
| Medium | 90,000 | 137 / 197 ms | 11.6 / 11.6 MB | 57 ms | 12.9 MB |
| Huge | 2,000,000 | 172 / 250 ms | 31.5 / 31.5 MB | 1.25 s | 55.5 MB |
| Ceiling | 20,000,000 | 559 / 719 ms | 117.6 / 183.9 MB | 17.27 s | 358.7 MB |
| Ceiling, paragraph first | 20,000,000 | 539 / 977 ms | 117.6 / 183.7 MB | 17.70 s | 354.0 MB |

Parsing and styling took 636 ms p95 for the ceiling fixture and 879 ms for the paragraph-first version. Drawing the first viewport used 60 and 69 ms p95 respectively, including text storage setup. The large-file runs retained about 19.88 million UTF-16 units after stripping Markdown syntax. [Raw samples and artifact hashes](headless-results.json)

Bundle size is the direct comparison. Both totals use logical file bytes, count symlinks once by their own length, and exclude system frameworks.

| Artifact | Native trial | Installed SimpleMD 0.3.0 |
| --- | ---: | ---: |
| Main executable | 480,256 B | 52,560 B |
| Electron Framework binary | | 205,832,368 B |
| App bundle | 488,491 B | 291,462,244 B |

The native bundle is about 597 times smaller. It uses system AppKit and includes the license for [swift-cmark 0.9.0](https://github.com/swiftlang/swift-cmark/tree/0.9.0). The Electron launcher depends on its bundled framework. These are the local bundle sizes of two products with different feature sets. Download size uses compression and requires its own comparison.

The December 8 scorecard records Electron at 1,080 ms p95 for cold launch, with a target of at most 800 ms. It records 247 ms p95 for the 20 MB first screen, with a target of at most 62 ms, and 161 to 290 ms p95 after the last window closes, with a target of at most 70 ms. Those timings use a windowed first-readable marker and an older revision. The native bitmap omits window creation, compositing and input readiness. Its physical footprint is a checkpoint, while the Electron gate samples a settled process tree. The scorecard's estimated 90 to 110 MB idle footprint is another distinct state. A speed or memory ratio needs a matched windowed run.

## What it covers

The reader opens a file from the command line or the Open command in the File menu, follows direct writes and atomic replacements, and keeps the last good render during a transient save. TextKit supplies selection, copy and find. It draws GitHub-flavored Markdown as native text and attachments, including headings, lists, task boxes, tables, code, links, images and quotes. Local raster images load from the document directory or beneath it. Remote images show their alt text. HTTP and HTTPS links open on click, and fragment links scroll to headings. HTML and code display as text. The reader never writes to the document.

Three headless Swift tests passed for GFM attributes, local image decoding and external file changes. The release binary rendered all five fixtures. A separate bitmap confirmed the table, styled text and inline image. The windowed measurement helper compiled. Keyboard handling, live scrolling, first visible text and windowed memory still need a GUI run.

## Work needed for parity

Rough estimates for one engineer, before editing or release work.

| Gap | Work |
| --- | --- |
| Large files | 2 to 4 weeks for viewport-first text storage and incremental layout, including find, scroll and reload under the 20 MB fixtures. |
| Math, Mermaid and highlighting | 3 to 6 weeks to reuse or replace the current renderers, then fit their output into TextKit and test scrolling, selection and theme changes. |
| MDX and GitHub fidelity | 3 to 5 weeks for inert MDX presentation, HTML and image rules, anchors, alerts and footnotes, plus the GitHub corpus. |
| Themes and configuration | 1 to 2 weeks for reading themes, typography and settings parity. |
| Windows | 6 to 12 weeks for a separate native reader and OS integration, plus physical-device checks. AppKit is macOS-only. |

## Reproduce

Run these from the repository root with Bun and the Command Line Tools.

```sh
swift test --package-path experiments/native-reader --jobs 2
nice -n 19 bun experiments/native-reader/measure.ts --headless 20 > native-headless.json
```

With approval for visible app runs, use a quiet Mac with Screen Recording allowed for the terminal. Keep the main display unobstructed. The script alternates which app launches first and measures the first captured frame containing matching document text. It takes one process-tree footprint snapshot five seconds after detecting that frame for each app and fixture. The comparison uses a fresh Electron development profile for each sample. Screen capture, refresh rate and OCR limit its timing precision.

```sh
bun install --cwd app --frozen-lockfile
bun run --cwd app install-electron
bun run build
bun experiments/native-reader/measure.ts --windowed 20 > native-vs-electron.json
```

For manual checks after approval, run `bun experiments/native-reader/measure.ts --prepare`. It prints the trial executable path. Pass a Markdown file to the executable, or open a file with Command-O. The bundle stays in the experiment's ignored `.build` directory.
