#!/bin/bash
set -euo pipefail
: "${MAC_SLOT_HELD:?use mac-slot}"
cd "$(dirname "$0")"
python3 - <<'PY'
from pathlib import Path
sample = Path('sample.md').read_bytes() + b'\n'
for n in [1,5]:
    size = n*1000000
    Path(f'.work/{n}MB.md').write_bytes((sample*(size//len(sample))).ljust(size,b' '))
PY
sysctl -n machdep.cpu.brand_string hw.memsize hw.ncpu
sw_vers
wc -c .work/page
for theme in light dark; do
    .work/page --headless-render ".work/blood-$theme.png" "$theme"
done
for n in 1 2 3 4 5; do
    uptime
    /usr/bin/time -l .work/page full 2>&1 | grep -E 'file=|maximum resident|peak memory'
    for file in sample.md .work/1MB.md .work/5MB.md; do
        /usr/bin/time -l .work/page bench "$file" 2>&1 | grep -E 'file=|scroll_ns|maximum resident|peak memory'
    done
done
