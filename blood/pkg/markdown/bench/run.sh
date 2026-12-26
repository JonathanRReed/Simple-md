#!/bin/bash
# Proof and numbers in one queued job, about four minutes:
#   ~/.local/bin/mac-slot run --project Simple-md-Blood --gb 4 --limit 420 -- blood/pkg/markdown/bench/run.sh
# Needs judge/build.sh once before. SEED picks other documents, ONLY=numbers skips the proof.
cd "$(dirname "$0")/.." || exit 1
: "${MAC_SLOT_HELD:?run through mac-slot}"
o="${ORACLE:-$HOME/.t3/projects/simple-md-blood/oracle}"; b=build/mdbench; s="${SEED:-100000}"; rc=0
sysctl -n machdep.cpu.brand_string; sw_vers -productVersion; git rev-parse --short HEAD
mkdir -p build; ./alone build mdbench.main --release --opt 3 -o "$PWD/$b" || exit 1
python3 -I judge/files.py build/files ../../../app/test/corpus/snapshots
four() { for i in 0 1 2 3; do $b "$1" $((s + i * $2)) "$2" || rc=1 & done; wait; }
if [ "$ONLY" != numbers ]; then
  echo "== proof, load $(sysctl -n vm.loadavg)"
  four edits 11000; four pieces 5000; four noise 300000
  for e in gfm cm github; do MOST=6000 judge/round.sh $e "$s" 2000000 ../../../app/test/corpus/snapshots/*.md > build/round.$e & done; wait
  cat build/round.gfm build/round.cm build/round.github
  python3 -I judge/pages.py $b ../../../app/test/corpus/snapshots | tail -1
  $b hostile 1000000 > build/hostile || rc=1; sort -t'>' -k2 -rn build/hostile | tail -1; grep SLOW build/hostile
fi
files="prose tables code readme line cjk"
for f in $files; do
  echo "== $f, load $(sysctl -n vm.loadavg)"
  $b speed build/files/$f.md; "$o/judge-gfm" time build/files/$f.md 11 | sed 's/|/, cmark-gfm |/'; $b md build/files/$f.md
done
echo "== 50 MB, load $(sysctl -n vm.loadavg)"; $b speed build/files/prose50.md
echo "== typing, load $(sysctl -n vm.loadavg)"; $b typing build/files
exit "$rc"
