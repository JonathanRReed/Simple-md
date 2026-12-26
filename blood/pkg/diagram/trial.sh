#!/bin/bash
# Run once on a frozen manifest. Keep the per-file outputs out of the report.
set -eu
: "${MAC_SLOT_HELD:?run through mac-slot}"
probe=${1:?path to the release probe}
mkdir -p .run
test ! -e .run/trial.tsv || { echo 'trial already scored' >&2; exit 1; }
uptime
python3 -B cases.py trial
test "$(wc -l < trial.tsv)" -eq 150
files=()
for ((i=0;i<150;i++)); do files+=(".run/trial-$i.mmd"); done
bun oracle.mjs "${files[@]}" &
old=$!
"$probe" "${files[@]}"
wait "$old"
uv run --python "$HOME/.local/bin/python3.12" judge.py trial
