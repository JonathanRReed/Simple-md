"""Render the same document with the insertion point in seven constructs."""
from pathlib import Path
import os
import subprocess
import sys

assert os.environ.get("MAC_SLOT_HELD")
here = Path(__file__).resolve().parent
source = here / "live.md"
out = here.parents[1] / "pkg/page/pictures/live"
out.mkdir(exist_ok=True)
cases = dict(heading="from the", bold="higher", link="trail map", table="2 km",
             code="swift", math="x^2", list="water bottle")
for name, word in cases.items():
    at = source.read_bytes().index(word.encode()) + 1
    subprocess.run([sys.argv[1], "--headless-render", source, out / (name + ".png"),
                    "--width", "854", "--height", "800", "--caret", str(at)], check=True)
