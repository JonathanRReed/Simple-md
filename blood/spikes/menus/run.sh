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
exit "$status"
