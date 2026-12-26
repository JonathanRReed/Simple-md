#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p build pictures
../../bloodw test menus_tests.blood &
tests=$!
../../bloodw build menus.main --dev -o build/menus
status=0
wait "$tests" || status=$?
uptime
sysctl -n machdep.cpu.brand_string
sw_vers
build/menus --headless-render build/offscreen.png || status=$?
perl -e 'alarm 7; exec @ARGV' build/menus --test || status=$?
uptime
perl -e 'alarm 80; exec @ARGV' build/menus --measure 2>build/measure.log || status=$?
uptime
python3 - <<'PYTHON'
import re
log = open("build/measure.log").read()
delays = sorted(map(float, re.findall(r"update w1 tag=10 delay=([0-9.]+)", log)))
assert len(delays) == 100 and "single idle" in log, log[-500:]
print("100 menu actions, nearest rank ms, p50", delays[49], "p95", delays[94], "max", delays[-1])
print(log.splitlines()[-1])
PYTHON
exit "$status"
