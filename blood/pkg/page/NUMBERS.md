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
