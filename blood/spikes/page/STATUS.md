# Finished December 26, 2026

The release build, headless renders, five queued measurement rounds and both comparison sets completed. Check and lint passed. See [the verdict and reproduction command](RESULT.md), [raw measurements](timings.txt) and [per-input differences](comparison.json).

The committed pictures are the visually reviewed pair. The repeat capture reproduced the light PNG exactly. The dark capture had small pixel differences, so the reviewed version stays in place. The spike does not test live scrolling, selection, link dispatch or arbitrary document rendering.
