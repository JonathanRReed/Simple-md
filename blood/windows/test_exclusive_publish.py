#!/usr/bin/env python3
"""Verify Windows smd_publish(.Exclusive) never overwrites a concurrent external file."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def main():
    exe = Path(sys.argv[1]).resolve()
    use_wine = sys.platform != "win32"
    prefix = ["wine"] if use_wine else []
    env = dict(os.environ)
    if use_wine:
        env.setdefault("WINEDEBUG", "-all")

    with tempfile.TemporaryDirectory(prefix="smd-pub-race-") as td:
        root = Path(td)
        src = root / "simplemd-old-1"
        dst = root / "dst"
        wsrc = ("Z:" + str(src)) if use_wine else str(src)
        wdst = ("Z:" + str(dst)) if use_wine else str(dst)
        p = subprocess.Popen(
            [*prefix, str(exe), "--publish-loop", wsrc, wdst],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            env=env,
        )
        overwrites = 0
        rounds = 600
        try:
            for i in range(rounds):
                dst.unlink(missing_ok=True)
                src.write_bytes(b"OLDMINE")
                p.stdin.write(b".")
                p.stdin.flush()
                t0 = time.perf_counter()
                target = t0 + (i % 100) * 0.000008
                while time.perf_counter() < target:
                    pass
                created = False
                try:
                    fd = os.open(dst, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                    os.write(fd, b"FOREIGN")
                    os.close(fd)
                    created = True
                except FileExistsError:
                    pass
                rc = int(p.stdout.readline().strip())
                if created and rc == 0 and dst.exists() and dst.read_bytes() == b"OLDMINE":
                    overwrites += 1
        finally:
            p.stdin.close()
            p.wait(timeout=15)
    print(f"exclusive publish race ({rounds} rounds): overwrites={overwrites}")
    assert overwrites == 0, f"smd_publish(.Exclusive) overwrote FOREIGN {overwrites} times"


if __name__ == "__main__":
    main()
