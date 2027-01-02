#!/usr/bin/env python3
"""Generate a deterministic 5,000,000-byte made-up agent work log (.md)."""
import sys
from pathlib import Path

TARGET = 5_000_000
HEADER = """# Latch Agent Work Log

Automated verification runs recorded by the local coding agent.

"""
ENTRIES = [
    "Checked `src/queue.ts` and ran `npm test`. All 42 unit tests passed.",
    "Ran `npm run lint` after tightening worker timeout types. No warnings.",
    "Verified cache eviction in `src/cache.ts` with `npm test`.",
    "Rebuilt CLI bundle with `npm run build` and checked `git diff --stat`.",
]


def build(out: Path) -> None:
    chunks = [HEADER]
    total = len(HEADER.encode("utf-8"))
    run = 1
    while total < TARGET:
        label = f"{run:,}"
        block = f"## Run {label}\n\n{ENTRIES[(run - 1) % len(ENTRIES)]}\n\n"
        chunks.append(block)
        total += len(block.encode("utf-8"))
        run += 1
    data = "".join(chunks).encode("utf-8")[:TARGET]
    if len(data) != TARGET:
        raise RuntimeError(f"Expected {TARGET} bytes, got {len(data)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "AGENT-LOG-5mb.md"
    build(dest)
    print(f"Wrote {dest} ({dest.stat().st_size} bytes)")
