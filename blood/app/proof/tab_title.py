"""Run through tools/proofs. The page must leave the native strip clear after switching back."""
import os
from pathlib import Path
from PIL import Image, ImageChops
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()/"session-proof"
    root.mkdir()
    first, second = root/"Sunday crossing.md", root/"Packing list.md"
    first.write_text("# Sunday crossing\n\nMeet at the west gate.")
    second.write_text("# Packing list\n\nBring a raincoat.")
    home = root/"home"
    home.mkdir()
    mode = os.getenv("TAB_APPEARANCE","light")
    (home/"config").write_text(f"appearance={mode}\nautosave=false\n")
    out = Path(os.environ.get("READING_PICTURES",root))
    out.mkdir(exist_ok=True, parents=True)
    def shot(key):
        path = out/f"{mode}-{key}.png"
        return f"shot {path}.page.png\nframe-picture {path}"
    steps = root/"steps"
    steps.write_text("\n".join([f"appearance {mode}",f"open {first}","resize {1040, 670}",shot("single"),
        f"open {second}","tabs geometry",shot("two"),"cmd 1",f"shown {first}",shot("return"),
        "menu 189","key 63235 0",shot("focus"),"key 27 0","cmd 2","cmd w",f"shown {first}",shot("again")]))
    run = subprocess.run([sys.argv[1],"--window-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),capture_output=True,text=True,timeout=15)
    if run.returncode:
        sys.exit(run.stderr)
    def strip(key):
        frame = Image.open(out/f"{mode}-{key}.png.page.png").convert("RGB")
        scale = frame.width/1040
        return frame.crop((0,0,frame.width,round(26*scale)))
    assert ImageChops.difference(strip("single"),strip("two")).getbbox(), "missing single title"
    assert not ImageChops.difference(strip("two"),strip("return")).getbbox(), "title under tabs"
    assert not ImageChops.difference(strip("single"),strip("again")).getbbox(), "title did not return"
