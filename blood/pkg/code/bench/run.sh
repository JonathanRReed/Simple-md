#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
: "${MAC_SLOT_HELD:?use mac-slot}"
mkdir -p build
sysctl -n machdep.cpu.brand_string > build/host
sysctl -n vm.loadavg >> build/host
BLOOD_JOBS=2 ../../bloodw build codebench.main --release --opt 3 -o build/bench
node bench/judge.mjs
sysctl -n vm.loadavg >> build/host
names=(samples/*)
./build/bench "${names[@]##*/}" > build/times
sysctl -n vm.loadavg >> build/host
cat build/host
grep -v "^hostile " build/times
node bench/corpus.mjs work
node bench/corpus.mjs held
python3 bench/report.py
