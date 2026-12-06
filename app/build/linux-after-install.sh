#!/bin/sh
set -eu
# The Electron executable is simplemd-app, leaving simplemd for the CLI.
link=/usr/bin/simplemd
target=/opt/SimpleMD/resources/native/simplemd
if [ "$(readlink "$link" 2>/dev/null || true)" = "$target" ]; then
  exit 0
fi
# -nT keeps a symlink to a directory or actual directory from becoming a destination.
if ln -snT "$target" "$link" 2>/dev/null; then
  exit 0
fi
if [ -e "$link" ] || [ -L "$link" ]; then
  printf '%s\n' "SimpleMD left existing $link in place. The bundled CLI is at $target." >&2
  exit 0
fi
printf '%s\n' "SimpleMD could not create $link." >&2
exit 1
