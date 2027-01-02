#!/bin/bash
# night.sh DIR APP CHECKED: everything that opens a window, one step after the other, on a Mac nobody uses.
#   DIR      prepared by local.py prepare; results land there
#   APP      SimpleMD Blood.app as it ships
#   CHECKED  the blood folder of the version whose window checks run
# Finished steps are noted in DIR/steps. Call it again after a stop: it goes on where it was. Ends with NIGHT DONE.
# MINUTES (115) limits one call. ROUNDS (10) and CHECKS (all) are only for a rehearsal.
set -u
here=$(cd "$(dirname "$0")" && pwd); H=${PROJECT:-$HOME/.t3/projects/simple-md-blood}
D=$1; APP=$2; W=$3
steps() { python3 -B "$here/steps.py" "$D" "$@"; }
steps verify && mkdir -p "$D/steps" || { echo "STOPPED: wrong step markers"; exit 1; }
export PERSON=1   # only real keys, clicks and movement count: the measuring tool resets the general idle time
end=$(( $(date +%s) + ${MINUTES:-115}*60 ))
say() { echo "$(date '+%b %d %H:%M:%S') $*"; }
# Minutes until the end of this call, or until the clock of the set if that comes first.
clock() { [ -n "${CLOCK:-}" ] && echo $(( ($(date -j -f '%Y-%m-%d %H:%M:%S' "$(date +%Y-%m-%d) $CLOCK:00" +%s) - $(date +%s)) / 60 )); }
left() { local a=$(( (end - $(date +%s)) / 60 )) b; b=$(clock) && [ "$b" -lt "$a" ] && a=$b; echo "$a"; }
load() { sysctl -n vm.loadavg | awk -v most="${LOAD:-4}" '{exit !($2 < most)}'; }
# Under 15 GB free nothing new starts, and a piece that runs is stopped the same way as when somebody comes back.
free() { df -g /System/Volumes/Data | awk 'NR==2{print $4}'; }
room() { [ "$(free)" -ge "${ROOM:-15}" ] || { say "STOPPED: only $(free) GB free on this Mac"; return 1; }; }
caffeinate -d -w $$ &  # the screen stays on as long as this runs, no setting is changed
trap 'rm -f "$H/MEASURING"' EXIT

# One set of the comparison in pieces. A piece ends at the first touch, the next one starts after 15 quiet minutes.
measure() { # NAME, options for local.py
    local name=$1 rc=0 through=
    shift
    [ -f "$D/steps/$name" ] && return 0
    [ "$(left)" -gt 3 ] || return 2
    steps resume "$name" "${ROUNDS:-10}" || return 1
    [ -f "$D/steps/$name" ] && return 0
    while [ "$(left)" -gt 3 ]; do
        room || return 1
        "$H/compare-3/quiet" >/dev/null || { sleep 20; continue; }
        touch "$H/MEASURING"
        for _ in $(seq 40); do load && break; sleep 15; done
        load || { say "still busy: $(sysctl -n vm.loadavg)"; rm -f "$H/MEASURING"; sleep 60; continue; }
        say "$name: a piece starts"
        (while sleep "${LOOK:-20}"; do room || { pkill -TERM -f "local.py run $D "; exit; }; done) & watch=$!
        (cd "$here" && python3 -B local.py run "$D" --minutes "$(left)" --app "$APP" --copies "$H/before-rivals" --previews --rounds "${ROUNDS:-10}" "$@"); rc=$?
        kill $watch 2>/dev/null; wait $watch 2>/dev/null
        rm -f "$H/MEASURING"
        if [ "$rc" = 75 ]; then
            [ "$(left)" -gt 3 ] || return 2
            sleep 10
            continue
        fi
        through=$(steps through) || return 1
        say "$name: the piece ended with $rc, complete through round $through"
        [ $rc = 0 ] && [ "$through" != "${ROUNDS:-10}" ] && { sleep 10; continue; }
        break
    done
    [ "$rc" = 75 ] && return 2
    [ "$rc" = 0 ] || { say "$name: stopped with an error"; return 1; }
    if [ ! -f "$D/local.json" ]; then
        # No time left, or the Mac was in use all along: nothing is wrong, the next call starts this set.
        [ "$(left)" -gt 3 ] || return 2
        say "$name: no result"; return 1
    fi
    # Take out what the apps registered and added, compare, and keep the results under the name of the set.
    (cd "$here" && python3 -B local.py clean "$D") || return 1
    local count=${ROUNDS:-10} clock
    if [ "$through" != "$count" ] && clock=$(clock) && [ "$clock" -le 3 ]; then
        (cd "$here" && python3 -B local.py close "$D") || { say "$name: the clock came too early"; return 1; }
        count=$through; say "$name: closed by the clock after $count whole rounds"
    fi
    steps publish "$name" "$count" || return 1
    [ "$through" = "$count" ] || return 2
    steps finish "$name" "$count" || return 1
}

windows() {
    [ -f "$D/steps/windows" ] && return 0
    cd "$W" || return 1
    N="$PWD/build/SimpleMD Blood.app/Contents/MacOS/simplemd-blood"; list=$D/steps/windows.list; done=$D/steps/windows.done
    if [ ! -f "$list" ]; then
        names=${CHECKS:-$(sed -n 's/^\[ \$# -gt 0 \] || set -- //p' tools/proofs | tr -d '\\') $(sed -n '/^\[ \$# -gt 0 \]/{n;p;}' tools/proofs) $(cat "$H/extra-proofs" 2>/dev/null)}
        for d in metal cpu; do for p in $names; do echo "$d $p"; done; done | awk '!seen[$0]++' | steps start-windows "$(git rev-parse HEAD)" || return 1
    fi
    [ "$(git rev-parse HEAD)" = "$(cat "$D/steps/windows.version")" ] && git diff --quiet || { say "not the version the window checks began with"; return 1; }
    while read -r d p <&3; do
        grep -Fqx "$d $p" "$done" && continue
        [ "$(left)" -gt 3 ] || return 2
        room || return 1
        for _ in 1 2 3; do
            out=$(WAIT=3600 SIMPLEMD_BLOOD_DRAW=$d lockf -k -t 600 "$H/timed.lock" "$HOME/.local/bin/mac-slot" run --project Simple-md-Blood --gb 6 --limit 280 -- tools/proofs "$N" "$p" 2>&1 </dev/null); rc=$?
            # Not run, or another program came to the front in the middle: that says nothing about the app.
            case "$out" in *"not run"*|*"active 1"*) [ $rc = 0 ] || { sleep 20; continue; };; esac
            break
        done
        # Somebody came back: this check still has to run.
        case "$out" in *"not run"*) [ $rc = 0 ] || return 2;; esac
        if [ $rc = 0 ]; then say "ok $d $p"; else say "FAIL $d $p"; echo "$out" | cut -c1-600; fi
        steps window-done "$d $p" || return 1
    done 3< "$list"
    say "window checks: $(wc -l < "$done" | tr -d ' ') of $(wc -l < "$list" | tr -d ' ')"
    steps mark windows
}

run() { "$@"; rc=$?; [ $rc = 0 ] && return 0; [ $rc = 2 ] && { say "call me again"; exit 2; }; say "STOPPED at $*"; exit 1; }
if [ -n "${SHORT:-}" ]; then
    # A short trial of a repaired tool: one rival and the old app's diary. Nothing of it counts.
    run measure open-1 --part open --only vscode compare
    ROUNDS=10 run measure diary --part diary
    say "NIGHT DONE"; exit 0
fi
if [ -n "${CLOCKS:-}" ]; then
    # CLOCKS="HH:MM HH:MM": opening, memory and the diary only. Each opening set ends at its own time, after a whole round.
    CLOCK=${CLOCKS% *} run measure open-1 --part open --only vscode zettlr obsidian markedit compare
    ROUNDS=10 run measure diary --part diary
    CLOCK=${CLOCKS#* } run measure open-2 --part open --only macdown
    [ -f "$D/steps/scroll" ] || steps mark scroll "not run, no time left" || { say "STOPPED: scrolling could not be left out"; exit 1; }
    run windows
    steps summary || { say "STOPPED: could not verify final results"; exit 1; }
    say "NIGHT DONE"; exit 0
fi
run measure open-1 --part open --only vscode zettlr obsidian markedit compare
run measure open-2 --part open --only macdown
ROUNDS=10 run measure diary --part diary
run measure scroll --part scroll --only vscode zettlr obsidian markedit macdown
run windows
steps summary || { say "STOPPED: could not verify final results"; exit 1; }
say "NIGHT DONE"
