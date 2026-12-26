# Guarded editor measurements

The final timing run used 05da307 on an Apple M4 Pro. These are headless release builds with CoreText and offscreen Metal. No result measures hardware input, the foreground compositor or display scanout.

From `blood/`, set `TMPDIR="$PWD/build/tmp/"` after creating the directory. Run `~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 150 -- python3 app/proof/editor_measure.py`. The script instruments an isolated copy. It uses paragraphs of 998 ASCII bytes and two line breaks. Load was 5.41, 4.31, 3.69 before the 5 MB file and 5.58, 4.38, 3.72 before 50 MB.

## Source input

Each cell gives p95 milliseconds for 100 consecutive single-letter insertions. The timer includes the Mac client's paste entry, the app round, input, Markdown, layout, frame submission and the offscreen fence. The aged cases first applied 100,000 scattered insertions through the session and page, then refreshed the client mirror once. They did not draw 100,000 frames.

| File | Start | Middle | End |
|---|---:|---:|---:|
| 5 MB fresh | 2.611 | 2.087 | 1.478 |
| 5 MB aged | 2.489 | 1.511 | 1.505 |
| 50 MB fresh | 3.455 | 1.670 | 0.888 |
| 50 MB aged | 3.750 | 2.607 | 1.522 |

Six of twelve cases missed 2 ms. The initial run before 7c1e0b8 and ff755b7 took 5.497 ms at the start of 50 MB and 6.392 ms in the aged middle. Its 50 MB load was 3.52, 2.99, 3.05. The Markdown lookup copied references to every segment. Source reshaped unchanged paragraphs, repopulated every accessible row and laid out hidden reader text. We removed that work and kept the UTF-16 mirror across mode switches. In the final run the mirror alone still took 0.911 ms p95 at the aged start and 0.002 ms at the end. These runs had different load and do not isolate the savings from each change.

- Read and Source alternated 20 times per file. Switching took 1.665 ms p95 at 5 MB and 1.673 ms at 50 MB. Both met 8 ms. Live switching needs a separate measurement.
- A single 1 MB paste into each aged file took 5.622 and 6.325 ms to the fence.
- One literal replacement of 50,000 matches in 950,000 bytes took 42.017 ms for planning and applying the session edit. This excludes the client mirror and the frame.
- After opening 5 MB and exercising the modes, physical footprint fell from 276.77 to 195.83 MiB across one 4.466 s idle interval. Graphics accounted for 134.55 MiB at the end. The process used 12.10 ms CPU, about 0.27% of one core. This includes the caret and event loop.
- The separate session test compared 50 MB against an outside version ten times. The final queued test run started at load 4.23, 3.78, 3.46. Scheduling took at most 6.667 microseconds. The 1,000 insertions took 9.333 microseconds p95 before layout. Each stale result caused a worker retry.

## Live Preview

Use the timing command with `calm` after the script name. One run at load 3.44, 3.52, 3.35 used the change in d2eec04. It compared the reader's painted text baselines with Live Preview at each source stop. It excluded replaced rows, checked that other text runs remained present, and scrolled to the caret before comparing. It recorded no missing focus and no vertical movement of an unaffected baseline.

| Proof document | Stops | Above, pt | Below, pt |
|---|---:|---:|---:|
| live.md | 467 | 0 | 0 |
| first.md | 10,284 | 0 | 0 |
| second.md | 2,007 | 0 | 0 |

There were no moved lines below to list. The check does not measure movement inside a replaced row, the horizontal shift of a long target, changes to document text, or the bounds of non-text drawings.

Run `python3 app/proof/live.py BINARY --reference` through mac-slot. The seven PNGs in `pictures/live/` use `--headless-render --caret BYTE`. I checked them, fixed a wrapped link collision, heading caret and duplicate list marker, then checked them again. The comparison shows the shared 0.5.0 Read renderer on the left and Blood Live Preview on the right. The old renderer has no active editor in this driver.

## Recovery and random checks

- `python3 app/proof/kills.py BINARY` at 5d8e26d, load 2.43, 3.35, 3.73. Each process had a simulated full disk at a random journal append and its first retry. All 17,204 acknowledged edits came back across 1,000 kills. Only the failure injection used a simulated write. The checkpoint, saves and recovery used real files.
- `python3 app/proof/loop_kills.py BINARY` at 2ee1d62, load 3.63, 3.37, 3.21. The headless window entered Source and typed alternating ASCII and CJK through the Mac client and the app loop. All 11,163 acknowledged edits came back across 1,000 kills. The supervisor killed after a random acknowledgement and delay. Both scripts require mac-slot. Neither proves pending edits survive or simulates power loss.
- `python3 app/proof/editor_measure.py 50000` through mac-slot with 3 GB and 315 seconds. Seeds 17, 51, 227 and 1229 ran once each at loads of 4.52, 3.80, 3.34 and 3.19 on the one-minute measure. All 200,000 steps passed after the indentation fix in d2eec04. The test compares the text, fresh Markdown tokens, the client mirror, source row visibility and live focus. Each seed undid to empty. This instrumented build preceded the fenced code color and paste changes. The loop mixes short insertions and replacements, heading commands, history and mode changes. The separate session test compares reader rows against a fresh layout with the Even shaper. Neither run covers the complete requested mixture of saves, outside races, composition, scrolling and layout.
