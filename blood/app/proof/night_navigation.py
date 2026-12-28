"""Measure the actual label runs emitted by the outline in each color pair."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from themes import contrast

assert os.environ["MAC_SLOT_HELD"]
def rgb(n):
    return tuple(n.to_bytes(3,"big"))
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    note=root/"Trip.md"
    note.write_text("# Harbor\n\nStart.\n\n## Ferry\n\nEnd.\n")
    steps=root/"steps"
    labels=["Files","Outline","Filter headings","Harbor","Ferry"]
    steps.write_text("\n".join([f"open {note}","menu 34",*["contrast-label "+s for s in labels]]))
    for index,family in enumerate(("editorial","github","solarized","contrast")):
        for theme in ["light","dark"]:
            profile=root/(family+theme)
            profile.mkdir()
            (profile/"config").write_text(f"appearance={theme}\ntheme-{theme}={family}-{theme}\nui-motion=off\n")
            run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
                SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
                timeout=15,capture_output=True,text=True)
            assert not run.returncode,run.stderr[-450:]
            values=[line.split()[1:] for line in run.stderr.splitlines() if line.startswith("contrast ")]
            assert len(values)==len(labels)
            ratios=[]
            for name,data in zip(labels,values):
                ink,back,frame,selected,rail,which=map(int,data[:6])
                assert index==which and (theme=="dark")== (data[-1]=="true")
                assert ink&255==255
                backgrounds=[back] if name in ("Outline","Filter headings") else [frame,selected]
                ratios.extend(contrast(rgb(ink>>8),rgb(bg)) for bg in backgrounds)
                assert contrast(rgb(rail),rgb(back))>=3,(family,theme,rail,back)
            assert min(ratios)>=4.5,(family,theme,ratios)
            print("outline",family,theme,min(ratios))
