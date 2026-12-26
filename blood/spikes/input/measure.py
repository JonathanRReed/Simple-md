"""Use exactly the first spike's file and nearest-rank calculation."""
import runpy
import subprocess

editor = runpy.run_path("../editor/measure.py")
path = editor["generate"](5_000_000, "\r\n")
proc = subprocess.run(["build/typing", "bench", str(path)], capture_output=True, text=True)
if proc.returncode:
    print(proc.stderr[-1000:])
    proc.check_returncode()
for i, name in enumerate(("start", "middle", "end")):
    samples = [int(line.split()[2]) for line in proc.stderr.splitlines()
               if line.startswith(f"sample {i} ")]
    assert len(samples) == 100
    print(name, "p50/p95/max ms", editor["summary"](samples))
