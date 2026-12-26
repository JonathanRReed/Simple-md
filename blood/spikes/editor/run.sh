#!/bin/bash
set -eu
cd "$(dirname "$0")"
: "${MAC_SLOT_HELD:?run through mac-slot}"
mkdir -p build pictures
../../bloodw --version
sysctl -n machdep.cpu.brand_string hw.memsize hw.logicalcpu
sw_vers
uptime
../../bloodw test >build/tests.log 2>&1 &
tests=$!
rc=0
../../bloodw build typing.main --release --opt 3 -o build/typing || rc=1
wait "$tests" || rc=1
cat build/tests.log
if [ -x build/typing ]; then
    python3 measure.py || rc=1
fi
exit "$rc"
