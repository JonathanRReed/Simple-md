#!/bin/bash
# Run explicit selections in a disposable workspace. Cross-platform source
# assertions read these upstream fixtures, but the Mac app never links them.
set -euo pipefail
cd "$(dirname "$0")/../.."
root=$PWD
cache=${SIMPLEMD_BLOOD_ROOT:-$HOME/.t3/projects/simple-md-blood}/cache/pkgs/git
rev=e81cbcb1b714fe58b5f7105029795fb684385674
for src in "$cache"/*.git; do
    if git --git-dir="$src" cat-file -e "$rev:pkg/ui" 2>/dev/null; then break; fi
done
mkdir -p spikes/host/build
work=$(mktemp -d "$root/spikes/host/build/suite.XXXXXX")
trap 'rm -rf "$work"' EXIT
mkdir -p "$work/pkg" "$work/spikes/host/menus"
cp -R pkg/ui "$work/pkg/"
cp workspace.blood "$work/"
cp -R spikes/menus/{native,*.blood} "$work/spikes/host/menus/"
sed 's/source: .Blood, //g; s/, allow_callbacks: .*]/ /' spikes/menus/package.blood > "$work/spikes/host/menus/package.blood"
cd "$work"
git --git-dir="$src" archive "$rev" tools/ui-preview/build.sh pkg/ui/{examples,android/host/native_activity.c,ios/Blood*,linux,win} | tar -xf -
sed -i '' 's/name: "motion"/name: "motion", source: .Blood/' pkg/ui/examples/package.blood
"$root/bloodw" pkg lock
export BLOOD_JOBS=1 BLOOD_TEST_VM=1
uptime
if [[ ${1:-} == --menus ]]; then
    shift
    mkdir -p build pictures
    "$root/bloodw" build menus.main --dev -o build/menus
    build/menus --headless-render build/offscreen.png
    cmp pictures/window.png "$root/spikes/menus/pictures/window.png"
fi
if [[ ${1:-} == --check ]]; then
    "$root/bloodw" check pkg/ui/
else
    "$root/bloodw" test "$@"
fi
uptime
