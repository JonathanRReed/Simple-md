#!/bin/sh
# clean.sh: closes what rounds.py started, removes rivals/run/ and our own traces, compares with rivals/before.json, lists what is left.
here=$(cd "$(dirname "$0")" && pwd); R="${HOME:?}/.t3/projects/simple-md-blood/rivals"; I=com.jonathanrreed.simplemd-compare
[ -f "$R/before.json" ] || { echo "no $R/before.json: run state.py before the first start"; exit 2; }
for p in $(cat "$R/run/pids" 2>/dev/null); do   # a number may belong to someone else by now: look at its program
    case "$(ps -o comm= -p "$p")" in "$R/run/"*) echo "closing $p"; kill "$p"; sleep 2; case "$(ps -o comm= -p "$p")" in "$R/run/"*) kill -9 "$p";; esac;; esac
done
left=$(ps -Ao pid=,comm= | grep -F "$R/run/" | grep -v grep) && { echo "still running, nothing removed:"; echo "$left"; exit 1; }
# Only ids with a dash and a name. Without them is the copy of 0.5.0 from December.
traces() {
    find "$HOME/Library" -maxdepth 1 -mindepth 1 -type d ! -name 'Mobile Documents' ! -name CloudStorage 2>/dev/null | while read -r d; do
        find "$d" -maxdepth 1 -mindepth 1 -name "$I-*" 2>/dev/null
    done
    find "$HOME/Library/Preferences/ByHost" "$HOME/Library/Application Support/com.apple.sharedfilelist/com.apple.LSSharedFileList.ApplicationRecentDocuments" -maxdepth 1 -name "$I-*" 2>/dev/null
    find "$(getconf DARWIN_USER_TEMP_DIR)" "$(getconf DARWIN_USER_CACHE_DIR)" -maxdepth 1 -name "$I-*" 2>/dev/null
}
for d in "$R/run/"*/; do defaults delete "$I-$(basename "$d")" 2>/dev/null; done
rm -rf "${R:?}/run"; sleep 1
traces | while read -r f; do echo "removing $f"; rm -r "${f:?}"; done
sleep 1; python3 "$here/state.py" "$R/after.json" >/dev/null; python3 "$here/../old-app/diff.py" "$R/before.json" "$R/after.json"; same=$?
echo "left in $R:"; ls -d "$R"/*; echo "traces left:"; traces
echo "Launch Services entries left:"
/System/Library/Frameworks/CoreServices.framework/Frameworks/LaunchServices.framework/Support/lsregister -dump | sed -n 's/^path: *//p' | grep -F "$R/" | sort -u
exit $same
