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
# Compile the affected and native tests first. Split the rest by file
# to avoid building a single native executable for the entire toolkit.
export BLOOD_JOBS=2 BLOOD_TEST_VM=1
log="$d/build/tests.log"
: > "$log"
tests() {
    uptime >> "$log"
    ./bloodw test "$@" >> "$log" 2>&1 || status=$?
}
tests pkg/ui/app/runner_internal_tests.blood pkg/ui/mac_smoke_tests.blood \
    pkg/ui/{authority,doc,handoff,render_plan,tokens} "$d/menus/menus_tests.blood"
wait "$pid" || status=$?
files=()
while read -r file; do
    files+=("$file")
    if (( ${#files[@]} == 24 )); then
        tests "${files[@]}"
        files=()
    fi
done < <(find pkg/ui -name '*_tests.blood' | grep -Ev '/(authority|doc|handoff|render_plan|tokens)/|/(runner_internal|mac_smoke)_tests.blood$' | sort)
if (( ${#files[@]} )); then tests "${files[@]}"; fi
tail -12 "$log"
(cd "$d/build" && mkdir -p pictures build && ./menus --headless-render build/offscreen.png)
cmp "$d/build/pictures/window.png" spikes/menus/pictures/window.png
uptime
exit "$status"
