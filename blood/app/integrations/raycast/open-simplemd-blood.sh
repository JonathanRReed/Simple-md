#!/bin/sh
# @raycast.schemaVersion 1
# @raycast.title Open in SimpleMD Blood
# @raycast.mode silent
# @raycast.packageName SimpleMD Blood
# @raycast.argument1 {"type":"text","placeholder":"File path, :line or #heading"}
set -eu
exec simplemd-blood -- "$1"
