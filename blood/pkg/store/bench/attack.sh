#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
: "${MAC_SLOT_HELD:?queue required}"
dir=$(mktemp -d)
trap 'rm -f "$dir/proof"; rmdir "$dir"' EXIT
sysctl -n machdep.cpu.brand_string vm.loadavg
sw_vers -productVersion
BLOOD_JOBS=2 ../../bloodw build storebench.main --release --opt 3 -o "$dir/proof"
"$dir/proof" merge &
merges=$!
python3 -u bench/attack.py "$dir/proof" &
race=$!
status=0
wait "$merges" || status=1
python3 -u bench/volumes.py "$dir/proof" || status=1
wait "$race" || status=1
exit "$status"
