#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
d=spikes/host
mkdir -p "$d/build"
mkdir "$d/menus"
trap 'rm -rf "$d/menus"' EXIT
cp -R spikes/menus/{native,*.blood} "$d/menus/"
sed 's/source: .Blood, //g; s/, allow_callbacks: .*]/ /' spikes/menus/package.blood > "$d/menus/package.blood"
./bloodw pkg lock
uptime
./bloodw build menus.main --dev -o "$d/build/menus" &
pid=$!
status=0
BLOOD_JOBS=1 BLOOD_TEST_COHORT=1 ./bloodw test pkg/ui/ "$d/menus/menus_tests.blood" > "$d/build/tests.log" 2>&1 || status=$?
wait "$pid" || status=$?
tail -12 "$d/build/tests.log"
(cd "$d/build" && mkdir -p pictures build && ./menus --headless-render build/offscreen.png)
cmp "$d/build/pictures/window.png" spikes/menus/pictures/window.png
uptime
exit "$status"
