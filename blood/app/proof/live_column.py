"""Keep the opening words still when Live reveals Markdown in the same row."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    out=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else root
    out.mkdir(parents=True,exist_ok=True)
    for mode in ["light","dark"]:
        home=root/mode
        home.mkdir()
        (home/"state").write_text("window = 0 0 1100 550\n")
        (home/"config").write_text(f"autosave=false\nappearance={mode}\nui-motion=off\n")
        raw="## Missing readings\n\nIf two readings are more than **four hours** apart, leave a gap."
        note=root/"Charts.md"
        note.write_text(raw)
        at=raw.index("four")
        shots=[out/f"column-{mode}-{key}.png" for key in ["plain","bold","edited","outside"]]
        steps=root/"steps"
        steps.write_text("\n".join([f"open {note}","menu 59","caret-phase off",f"writing-select {len(raw)} {len(raw)}",
            f"shot {shots[0]}",f"writing-select {at} {at+4}",f"shot {shots[1]}","type six","live-rendered",
            f"shot {shots[2]}",f"writing-select {len(raw)-1} {len(raw)-1}",f"shot {shots[3]}","menu 54"]))
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),
            SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),text=True,capture_output=True,timeout=18)
        assert not p.returncode,p.stderr[-420:]
        left=[]
        for path in shots:
            with Image.open(path) as image:
                gray=image.convert("L")
                region=gray.crop((120,180,920,400))
                bounds=region.point(lambda v:255 if (v>145 if mode=="dark" else v<120) else 0).getbbox()
                assert bounds
                left.append(120+bounds[0])
        print(mode,left)
        assert max(left)-min(left)<=1,left
