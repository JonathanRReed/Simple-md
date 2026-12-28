"""Measure launch to the first visible note heading in private Xvfb."""

from pathlib import Path
import os
import statistics
import subprocess
import sys
import tempfile
import time
from Xlib import X, display

assert sys.platform == "linux" and os.getenv("SIMPLEMD_XVFB") == "1"
exe = Path(sys.argv[1]).resolve()
server = display.Display()
root = server.screen().root
print("load before", os.getloadavg(), flush=True)
for size in [2048, 5_000_000]:
    samples = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "Launch.md"
        prefix = b"# Night ferry\n\n"
        line = b"Follow the path to the ferry. Look for the blue gate.\n\n"
        path.write_bytes(prefix + (line * (size // len(line) + 1))[: size - len(prefix)])
        assert path.stat().st_size == size
        for i in range(5):
            profile = Path(tmp) / str(i)
            profile.mkdir()
            (profile / "config").write_text("appearance = light\n")
            env = dict(os.environ, HOME=tmp, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_SCALE="1")
            start = time.monotonic_ns()
            proc = subprocess.Popen([exe, path], env=env)
            try:
                win = None
                while True:
                    assert proc.poll() is None and time.monotonic_ns() - start < 15_000_000_000
                    if win is None:
                        win = next(
                            (
                                w
                                for w in root.query_tree().children
                                if w.get_attributes().map_state == X.IsViewable
                                and w.get_geometry().width == 900
                            ),
                            None,
                        )
                    if win:
                        data = win.get_image(125, 60, 390, 80, X.ZPixmap, 0xFFFFFFFF).data
                        if (
                            sum(v < 100 for v in data[2::4]) > 500
                            and "ferry" in (win.get_wm_name() or "").lower()
                        ):
                            break
                    time.sleep(0.003)
                elapsed = (time.monotonic_ns() - start) / 1e6

                def rss():
                    return (
                        int(Path(f"/proc/{proc.pid}/status").read_text().split("VmRSS:")[1].split()[0]) / 1024
                    )

                first = rss()
                time.sleep(2)
                later = rss()
                samples.append((round(elapsed, 1), round(first, 1), round(later, 1)))
                print(size, i + 1, *samples[-1], flush=True)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
                server.sync()
    print(
        size,
        "median ms and RSS MiB at first heading and two seconds later",
        *[statistics.median(col) for col in zip(*samples)],
    )
print("load after", os.getloadavg())
