#!/bin/sh
# Builds the two reference parsers and the judge. The sources live outside the repo:
#   ~/.t3/projects/simple-md-blood/oracle/{cmark-gfm,cmark}   (git clones, see README)
set -e
here="$(cd "$(dirname "$0")" && pwd)"
o="${ORACLE:-$HOME/.t3/projects/simple-md-blood/oracle}"
for p in cmark-gfm cmark; do
  [ -f "$o/$p/build/src/lib$p.a" ] || {
    cmake -S "$o/$p" -B "$o/$p/build" -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DCMARK_SHARED=OFF -DCMARK_TESTS=OFF -DBUILD_TESTING=OFF >/dev/null
    cmake --build "$o/$p/build" -j2 >/dev/null
  }
done
g="$o/cmark-gfm"; c="$o/cmark"
# After it has seen all runs of backticks once, cmark forgets the last one of a length when it closes an
# earlier span of that length, and then shows a later span as text. The specification has no such rule.
for p in cmark cmark-gfm; do
  sed 's/if (numticks <= MAXBACKTICKS)/if (numticks <= MAXBACKTICKS \&\& !subj->scanned_for_backticks)/' "$o/$p/src/inlines.c" > "$o/inlines-$p.c"
done
clang -O2 -o "$o/judge-gfm" "$here/judge.c" "$o/inlines-cmark-gfm.c" -DGFM -I"$g/src" -I"$g/extensions" -I"$g/build/src" -I"$g/build/extensions" \
  "$g/build/extensions/libcmark-gfm-extensions.a" "$g/build/src/libcmark-gfm.a"
# cmark 0.31.2 skips a blank line inside a list when the line before it was blank or it thinks so. That
# shortcut leaves blocks open that the specification closes, so the judge has it switched off.
sed 's/container->flags & CMARK_NODE__LIST_LAST_LINE_BLANK &&/0 \&\&/' "$c/src/blocks.c" > "$o/blocks-cm.c"
clang -O2 -o "$o/judge-cm" "$here/judge.c" "$o/blocks-cm.c" "$o/inlines-cmark.c" -I"$c/src" -I"$c/build/src" "$c/build/src/libcmark.a"
ls -la "$o"/judge-*
