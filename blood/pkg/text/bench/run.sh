#!/bin/bash
# Proof and numbers in one queued job: over a million checked edits, then the measurements one after another.
#   ~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 400 -- blood/pkg/text/bench/run.sh
cd "$(dirname "$0")/.." || exit 1
: "${MAC_SLOT_HELD:?run through mac-slot}"
mkdir -p build
rc=0
sysctl -n machdep.cpu.brand_string; sw_vers -productVersion; git rev-parse --short HEAD
BLOOD_JOBS=2 ../../bloodw build textbench.main --release --opt 3 -o build/bench || exit 1
echo "== proof, load $(sysctl -n vm.loadavg)"; time ./prove.sh "${FIRST_SEED:-1000}" "${SEEDS:-85}" || rc=1
for file in "prose 5" "line 5" "prose 50" "line 50"; do
    echo "== $file MB, load $(sysctl -n vm.loadavg)"
    # shellcheck disable=SC2086
    ./build/bench $file || rc=1
done
echo "== the prototype's flat table, load $(sysctl -n vm.loadavg)"
./build/bench prose 5 flat & ./build/bench prose 50 flat; wait $! || rc=1
rm -f build/bench
exit "$rc"
