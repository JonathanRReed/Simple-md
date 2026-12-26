#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build/pkg build/spikes/host
root=$(cd ../.. && pwd)
# Use the same workspace layout as spikes/host without changing its manifest.
cp ../../workspace.blood build/
for p in ui text; do
    rsync -a --delete --exclude .blood --exclude build "../../pkg/$p/" "build/pkg/$p/"
done
mkdir -p build/spikes/host/input
cp -R native *.blood build/spikes/host/input/
cd build
export BLOOD_JOBS=2
"$root/bloodw" pkg lock
if [[ ${1:-} == check ]]; then exec "$root/bloodw" check spikes/host/input; fi
uptime
"$root/bloodw" build typing.main --release --opt 3 -o typing
if [[ ${1:-} == prove ]]; then
    ./typing prove
    cd ..
    uptime
    python3 measure.py
else
    ./typing
fi
uptime
