#!/bin/bash
set -eu
: "${MAC_SLOT_HELD:?run through mac-slot}"
mkdir -p .run
files=()
for src in examples/*.mmd; do
    dest=".run/sheet-${src##*/}"
    cp "$src" "$dest"
    files+=("$dest")
done
bun oracle.mjs "${files[@]}" &
oracle=$!
../../bloodw build probe.main --release -o .run/compare
.run/compare "${files[@]}"
wait "$oracle"
uv run --python "$HOME/.local/bin/python3.12" judge.py examples
