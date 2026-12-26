#!/bin/bash
set -euo pipefail
: "${MAC_SLOT_HELD:?use mac-slot}"
cd "$(dirname "$0")"
mkdir -p .work pictures
bun reference.ts >.work/reference.log 2>&1 &
ref=$!
../../bloodw build page.main --release -o .work/page
wait "$ref" || cat .work/reference.log
bash measure.sh | tee .work/timings
bun reference.ts --compare >.work/corpus.log 2>&1 || { tail -50 .work/corpus.log; exit 1; }
for theme in light dark; do
    magick .work/{old,blood}-$theme.png +append -strip -define png:compression-level=9 "pictures/$theme.png"
done
