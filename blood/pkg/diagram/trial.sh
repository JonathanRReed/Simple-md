#!/bin/bash
# Run once on a frozen manifest. Keep the per-file outputs out of the report.
set -eu
: "${MAC_SLOT_HELD:?run through mac-slot}"
probe=${1:?path to the release probe}
split=${2:-trial}
case "$split" in trial|round|third) ;; *) exit 2 ;; esac
mkdir -p .run
test ! -e .run/"$split".tsv || { echo 'trial already scored' >&2; exit 1; }
uptime
if [ "$split" = third ]; then python3 -B public.py third; else python3 -B cases.py "$split"; fi
test "$(wc -l < "$split".tsv)" -eq 150
files=()
for ((i=0;i<150;i++)); do files+=(".run/$split-$i.mmd"); done
bun oracle.mjs "${files[@]}" &
old=$!
"$probe" "${files[@]}"
wait "$old"
uv run --python "$HOME/.local/bin/python3.12" judge.py "$split"
