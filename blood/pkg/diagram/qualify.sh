#!/bin/bash
set -eu
: "${MAC_SLOT_HELD:?run through mac-slot}"
sysctl -n machdep.cpu.brand_string
uptime
../../bloodw build probe.main --release -o .run/native
python3 stress.py
.run/native .run/stress-*.mmd
.run/native .run/bench-*.mmd
bun oracle.mjs .run/bench-*.mmd
uptime
.run/native --fuzz .run/work-*.mmd
uptime
