#!/bin/bash
set -eu
cd "$(dirname "$0")"
: "${MAC_SLOT_HELD:?run through mac-slot}"
mkdir -p build pictures
../../bloodw --version
sysctl -n machdep.cpu.brand_string hw.memsize hw.logicalcpu
sw_vers
uptime
BLOOD_NO_VERDICT_CACHE=1 ../../bloodw test --engine native --timeout 45 >build/tests.log 2>&1 &
tests=$!
rc=0
rm -f build/typing
../../bloodw build typing.main --release --opt 3 -o build/typing || rc=1
wait "$tests" || rc=1
cat build/tests.log
if [ -x build/typing ]; then
    python3 measure.py || rc=1
fi
exit "$rc"
