#!/bin/bash
# Select one batch per queue job. Run from blood with spikes/host/test.sh N.
set -euo pipefail
cd "$(dirname "$0")/../.."
suite=spikes/host/suite.sh
files=()
while read -r file; do
    files+=("$file")
done < <(find pkg/ui -name '*_tests.blood' | grep -Ev '/(authority|doc|handoff|render_plan|tokens)/|/(runner_internal|mac_smoke)_tests.blood$' | LC_ALL=C sort)
# Limit each compiler invocation. A single selection of the first 23 files
# exceeds the Mac queue's 6 GB limit with Blood 0.0.29.
run_files() {
    local first=$1 end=$2
    if (( end > ${#files[@]} )); then end=${#files[@]}; fi
    while (( first < end )); do
        local count=$((end-first))
        if (( count > 8 )); then count=8; fi
        "$suite" "${files[@]:first:count}"
        first=$((first+count))
    done
}
case ${1:-} in
    0) "$suite" --menus pkg/ui/app/runner_internal_tests.blood pkg/ui/mac_smoke_tests.blood \
        pkg/ui/{authority,doc,handoff,render_plan,tokens} spikes/host/menus/menus_tests.blood ;;
    1) run_files 0 23 ;;
    2) run_files 23 47 ;;
    3) run_files 47 71 ;;
    4) run_files 71 84 ;;
    5) run_files 84 "${#files[@]}" ;;
    *) echo "Choose batch 0 to 5" >&2; exit 2 ;;
esac
