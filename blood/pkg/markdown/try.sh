#!/bin/sh
# Builds the tool into build/ and runs the official examples.
cd "$(dirname "$0")" || exit 1
mkdir -p build; ./alone light build mdbench.main ${1:---release} -o "$PWD/build/mdbench" 2>&1 | tail -${LINES_OF:-3} || exit 1
for f in commonmark-0.31.2 commonmark-regression; do build/mdbench examples examples/$f.txt cm; done
for f in gfm-0.29 gfm-regression; do build/mdbench examples examples/$f.txt gfm-tags; done
build/mdbench examples examples/gfm-extensions.txt gfm
