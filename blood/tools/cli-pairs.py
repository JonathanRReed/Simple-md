"""Time alternating baseline and candidate processes. Run from blood through mac-slot."""
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
before, after = [Path(name).resolve() for name in sys.argv[1:]]
print("loads", os.getloadavg())
with tempfile.TemporaryDirectory(dir="build") as td:
    root = Path(td).resolve()
    note = root/"open.md"
    note.write_text("# Heading\n\nA short **paragraph**.\n")
    steps = root/"steps"
    steps.write_text(f"open {note}\nsay\n")
    for mode in ["--headless-drive", "--headless-render"]:
        timings = [[], []]
        for i in range(48):
            for n in [i % 2, 1 - i % 2]:
                args = [steps] if mode == "--headless-drive" else [
                    Path("app/proof/first.md").resolve(), root/f"{n}-{i}.png"]
                env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/f"{i}-{n}"))
                start = time.monotonic()
                result = subprocess.run([(before, after)[n], mode, *args], env=env,
                                        check=True, capture_output=True, timeout=8)
                timings[n].append(round((time.monotonic()-start)*1000, 2))
                if mode == "--headless-drive":
                    assert b"open.md ready true" in result.stderr
                else:
                    assert args[-1].read_bytes().startswith(b"\x89PNG")
                    args[-1].unlink()
        differences = sorted(b-a for a,b in zip(*timings))
        print(mode, "medians in ms", *map(median,timings),
              "paired median change", round(median(differences),2),
              "middle half", round(differences[12],2), round(differences[35],2))
print("loads", os.getloadavg())
