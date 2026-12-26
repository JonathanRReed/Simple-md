#!/bin/sh
# judge/round.sh ENGINE SEED COUNT [FILE...]: compares random documents and shrinks what differs.
o="${ORACLE:-$HOME/.t3/projects/simple-md-blood/oracle}"
engine=$1; seed=$2; count=$3; shift 3
here="$(dirname "$0")"
judge="$o/judge-$engine"; [ "$engine" = github ] && judge="$o/judge-gfm"
"$judge" gen "$seed" "$count" "$@" | "$here/../build/mdbench" compare "$engine" dump | python3 -I "$here/shrink.py" "$judge" "$here/../build/mdbench" "$engine" "${MOST:-300}"
