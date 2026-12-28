"""Exercise an image decode error without changing files or causing external reads."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    out=Path(os.environ.get("READING_PICTURES",root))
    out.mkdir(exist_ok=True,parents=True)
    for name in ["moon.png","wave.svg"]:
        shutil.copy(Path(__file__).resolve().parents[2]/"spikes/page"/name,root/name)
    single=root/"single.md"
    pair=root/"pair.md"
    single.write_text("![Moon](moon.png)\n\n![Absent](missing.png)\n")
    pair.write_text("![Moon](moon.png)\n\n![Absent](missing.png)\n\n![Tide](wave.svg)")
    distant=root/"distance.md"
    distant.write_text("![Moon](moon.png)\n\n"+"Waves.\n\n"*180+"![Tide](wave.svg)")
    steps=root/"steps"
    steps.write_text("\n".join([f"open {pair}", "reader-idle", "key 13 0", "reader-idle",
        "viewer-controls 2 3", "picture moon.png", "key 63234 0", "picture wave.svg",
        "info-has 2 / 2    160 × 80    Tide", "key 63235 0", "picture moon.png", "key 27 0",
        f"open {single}","menu 92","reader-idle","key 13 0","picture moon.png","viewer-controls 1 1",
        "key 63235 0","picture moon.png","key 27 0","menu 92",
        f"open {distant}","reader-idle","key 13 0","picture moon.png","viewer-controls 1 1","key 27 0",
        "scroll -50000","reader-idle","key 13 0","picture wave.svg","viewer-controls 1 1","key 27 0",
        "scroll 50000","reader-idle","key 13 0","picture moon.png","viewer-controls 1 1","key 27 0",
        f"open {single}", "reader-idle", "key 13 0", "reader-idle", "viewer-controls 1 1",
        "info-has 160 × 80    Moon", "decode-failed", f"shot {out}/retained.png", "viewer-controls 1 1",
        "picture moon.png", "key 27 0", "picture closed"]))
    run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
        capture_output=True,text=True,timeout=15)
    if run.returncode: sys.exit(run.stderr)
print("Gallery sizing, skipped failures, navigation and fallback passed")
