"""Render the same document with the insertion point in seven constructs."""
from pathlib import Path
import os
import subprocess
import sys

assert os.environ.get("MAC_SLOT_HELD")
here = Path(__file__).resolve().parent
source = here / "live.md"
out = Path(os.environ.get("SIMPLEMD_LIVE_PICTURES", here.parents[1] / "pkg/page/pictures/live"))
out.mkdir(exist_ok=True)
cases = dict(heading="from the", bold="higher", link="trail map", table="2 km",
             code="swift", math="x^2", list="water bottle")
for name, word in cases.items():
    at = source.read_bytes().index(word.encode()) + 1
    subprocess.run([sys.argv[1], "--headless-render", source, out / (name + ".png"),
                    "--width", "854", "--height", "800", "--caret", str(at)], check=True)

# The shared reference driver renders 0.5.0 in Read. It has no live caret.
if "--reference" in sys.argv:
    case = here.parents[1] / "build" / "old-reader"
    case.mkdir(parents=True,exist_ok=True)
    subprocess.run(["bun", here.parents[1]/"spikes/page/reference.ts"],
                   env=dict(os.environ, READER_OUT=str(case), READER_FILE=str(source)),
                   check=True,timeout=35,stdout=subprocess.DEVNULL)
    subprocess.run(["magick",case/"old-light.png",out/"link.png","+append","-strip",
                    out/"reader-and-live.png"],check=True)

complex_source = here / "complex.md"
for name,word in dict(long="walking-directions", quote="nested branch", wrapped="several lines",
                      html="stays on", footnote="route").items():
    at = complex_source.read_bytes().index(word.encode())+1
    subprocess.run([sys.argv[1],"--headless-render",complex_source,out/(name+".png"),
                    "--width","540","--height","910","--caret",str(at)],check=True)
