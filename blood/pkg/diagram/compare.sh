#!/bin/bash
set -eu
: "${MAC_SLOT_HELD:?run through mac-slot}"
sysctl -n machdep.cpu.brand_string
uptime
../../bloodw build probe.main --release -o .run/compare
python3 cases.py work held real
files=(.run/{work,held,real,sheet}-*.mmd)
bun oracle.mjs "${files[@]}" &
oracle=$!
.run/compare "${files[@]}"
wait "$oracle"
uv run --python "$HOME/.local/bin/python3.12" judge.py work held real
while read -r kind a b c; do sh gallery.sh "$kind" "$a" "$b" "$c"; done < gallery.txt
uptime
