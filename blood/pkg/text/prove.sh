#!/bin/bash
# Runs the property tests over many seeds, four processes at a time, and fails if one of them fails.
# usage: prove.sh FIRST_SEED SEEDS_PER_PROCESS   (2,000 + 1,000 + 100 edits for each seed)
cd "$(dirname "$0")" || exit 1
mkdir -p build
export BLOOD_NO_VERDICT_CACHE=1 BLOOD_JOBS=2
run() { ../../bloodw test --engine native --release -k 'random edits' --seeds "$1:$2" >"build/prove$3.log" 2>&1; }
run "$1" 1 0 || { cat build/prove0.log; exit 1; }
pids=()
for k in 0 1 2 3; do run $(($1 + k * $2)) "$2" "$k" & pids+=($!); done
rc=0
for p in "${pids[@]}"; do wait "$p" || rc=1; done
for k in 0 1 2 3; do cat "build/prove$k.log"; done
echo "edits: $((4 * $2 * 3100)) rc=$rc"
exit "$rc"
