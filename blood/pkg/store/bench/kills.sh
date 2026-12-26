#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
: "${MAC_SLOT_HELD:?queue required}"
mkdir -p build
sysctl -n machdep.cpu.brand_string vm.loadavg
sw_vers -productVersion
BLOOD_JOBS=2 ../../bloodw build storebench.main --release --opt 3 -o build/proof
time build/proof "$1"
