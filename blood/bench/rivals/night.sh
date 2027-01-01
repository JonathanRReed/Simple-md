#!/bin/bash
# night.sh DIR APP CHECKED: everything that opens a window, one step after the other, on a Mac nobody uses.
#   DIR      prepared by local.py prepare; results land there
#   APP      SimpleMD Blood.app as it ships
#   CHECKED  the blood folder of the version whose window checks run
# Finished steps are noted in DIR/steps. Call it again after a stop: it goes on where it was. Ends with NIGHT DONE.
# MINUTES (115) limits one call. ROUNDS (10) and CHECKS (all) are only for a rehearsal.
set -u
here=$(cd "$(dirname "$0")" && pwd); H=${PROJECT:-$HOME/.t3/projects/simple-md-blood}
D=$1; APP=$2; W=$3; mkdir -p "$D/steps"
export PERSON=1   # only real keys, clicks and movement count: the measuring tool resets the general idle time
end=$(( $(date +%s) + ${MINUTES:-115}*60 ))
say() { echo "$(date '+%b %d %H:%M:%S') $*"; }
left() { echo $(( (end - $(date +%s)) / 60 )); }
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
    if [ -f "$D/$name.json" ] && [ ! -f "$D/local.json" ]; then
        cp "$D/$name.json" "$D/local.json" || return 1
    fi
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
        through=$(python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(d['complete_through'])" "$D/local.json" 2>/dev/null)
        say "$name: the piece ended with $rc, complete through round $through"
        [ $rc = 0 ] && [ "$through" != "${ROUNDS:-10}" ] && { sleep 10; continue; }
        break
    done
    if [ ! -f "$D/local.json" ]; then
        # No time left, or the Mac was in use all along: nothing is wrong, the next call starts this set.
        [ "$(left)" -gt 3 ] || return 2
        say "$name: no result"; return 1
    fi
    # Take out what the apps registered and added, compare, and keep the results under the name of the set.
    # A leftover checkpoint must never replace the result for a different note.
    python3 -B - "$D/local.json" "$name" <<'P' || return 1
import json, sys
if json.load(open(sys.argv[1]))['part'] != sys.argv[2].split('-')[0]:
    sys.exit('Checkpoint belongs to another set')
P
    (cd "$here" && python3 -B local.py clean "$D") || return 1
    cp "$D/local.json" "$D/$name.json" || return 1
    (cd "$here" && python3 -B - "$D" <<'P'
import sys, local
from pathlib import Path
d = Path(sys.argv[1]); wrong = local.unexpected(local.load(d/'before.json'), local.load(d/'after.json'))
print('DIFFERENT' if wrong else 'nothing of this Mac differs', *wrong); sys.exit(bool(wrong))
P
    ) || return 1
    rm "$D/local.json" "$D/after.json"
    [ "${rc:-1}" = 0 ] || { say "$name: stopped with an error"; return 1; }
    [ "${through:-}" = "${ROUNDS:-10}" ] || return 2
    # A failed control invalidates the whole scrolling set, including our own views.
    if [ "$name" = scroll ] && python3 -B - "$D/$name.json" <<'P'
import json, sys
d = json.load(open(sys.argv[1]))
if d['scroll']: sys.exit(1)
print('recorder check failed, nobody was scrolled')
for app, reason in d['skipped']['scroll'].items(): print('left out', app, 'scroll', reason)
P
    then
        touch "$D/steps/$name"
        return 0
    fi
    # Every set must hold our own app in every round.
    (cd "$here" && python3 -B - "$D/$name.json" "${ROUNDS:-10}" <<'P'
import json, sys
d = json.load(open(sys.argv[1])); n = int(sys.argv[2])
if d['part'] == 'diary':
    import diary
    if d['rounds'] != n or not diary.complete(d):
        sys.exit('Diary set not complete')
    sys.exit(0)
for app in ('ours', 'ours-source'):
    have = {r['round'] for r in d['runs'] if r['app'] == app and r['outcome'] == 'ok'}
    if have != set(range(n+1)): sys.exit(f'{app} is not in every round: {sorted(have)} {d["left_out"].get(app)}')
for app, why in d['left_out'].items(): print('left out:', app, why)
print('skipped:', d['skipped'] if d['part'] != 'open' else '-', 'missing:', d['missing'], 'failed:', [r for r in d['runs'] if r['outcome'] != 'ok'])
P
    ) || { say "$name: our own app is missing"; return 1; }
    touch "$D/steps/$name"
}

windows() {
    [ -f "$D/steps/windows" ] && return 0
    cd "$W" || return 1
    N="$PWD/build/SimpleMD Blood.app/Contents/MacOS/simplemd-blood"; list=$D/steps/windows.list; done=$D/steps/windows.done
    if [ ! -f "$list" ]; then
        names=${CHECKS:-$(sed -n 's/^\[ \$# -gt 0 \] || set -- //p' tools/proofs | tr -d '\\') $(sed -n '/^\[ \$# -gt 0 \]/{n;p;}' tools/proofs) $(cat "$H/extra-proofs" 2>/dev/null)}
        for d in metal cpu; do for p in $names; do echo "$d $p"; done; done | awk '!seen[$0]++' > "$list"; : > "$done"
        git rev-parse HEAD > "$D/steps/windows.version"
    fi
    [ "$(git rev-parse HEAD)" = "$(cat "$D/steps/windows.version")" ] && git diff --quiet || { say "not the version the window checks began with"; return 1; }
    while read -r d p <&3; do
        grep -qx "$d $p" "$done" && continue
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
        echo "$d $p" >> "$done"
    done 3< "$list"
    say "window checks: $(wc -l < "$done" | tr -d ' ') of $(wc -l < "$list" | tr -d ' ')"
    touch "$D/steps/windows"
}

run() { "$@"; rc=$?; [ $rc = 0 ] && return 0; [ $rc = 2 ] && { say "call me again"; exit 2; }; say "STOPPED at $*"; exit 1; }
run measure open-1 --part open --only vscode zettlr obsidian markedit
run measure open-2 --part open --only macdown
measure scroll --part scroll --only vscode zettlr obsidian markedit macdown; rc=$?
[ $rc = 2 ] && { say "call me again"; exit 2; }
[ $rc = 0 ] || say "no complete scrolling set"
ROUNDS=10 run measure diary --part diary
run windows
python3 -B - "$D" <<'P' || exit 1
import json, sys
from pathlib import Path
for file in ('open-1','open-2','scroll','diary'):
    path = Path(sys.argv[1])/(file+'.json')
    if not path.exists():
        continue
    try:
        d = json.loads(path.read_text())
    except ValueError:
        print('unreadable set', file)
        continue
    measures = 'scroll' if file == 'scroll' else 'opening and memory'
    for app, reason in d.get('left_out', {}).items():
        if reason != 'measured in another group':
            print('left out', file, app, measures, reason)
    for kind, apps in d.get('missing', {}).items():
        for app, reason in apps.items(): print('left out', file, app, kind, measures, reason)
    if file == 'scroll':
        for app, reason in d['skipped']['scroll'].items(): print('left out', file, app, 'scroll', reason)
    for row in d.get('runs', []):
        if row.get('round') and row.get('settled') is False:
            print('left out', file, row['app'], row['kind'], 'memory did not settle in round', row['round'])
P
say "NIGHT DONE"
