#!/bin/bash
# Select one batch per queue job. Run from blood with spikes/host/test.sh N.
set -euo pipefail
cd "$(dirname "$0")/../.."
suite=spikes/host/suite.sh
files=()
while read -r file; do
    files+=("$file")
done < <(find pkg/ui -name '*_tests.blood' | grep -Ev '/(authority|doc|handoff|render_plan|tokens)/|/(runner_internal|mac_smoke)_tests.blood$' | LC_ALL=C sort)
case ${1:-} in
    0) "$suite" --menus pkg/ui/app/runner_internal_tests.blood pkg/ui/mac_smoke_tests.blood \
        pkg/ui/{authority,doc,handoff,render_plan,tokens} spikes/host/menus/menus_tests.blood ;;
    1) "$suite" "${files[@]:0:23}" ;;
    2) "$suite" "${files[@]:23:24}" ;;
    3) "$suite" "${files[@]:47:24}" ;;
    4) "$suite" "${files[@]:71:13}" ;;
    5) "$suite" "${files[@]:84}" ;;
    *) echo "Choose batch 0 to 5" >&2; exit 2 ;;
esac
