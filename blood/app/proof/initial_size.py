"""Compare default window sizes at 2x on a generated note in each appearance."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
out=Path("build/pictures").resolve()
out.mkdir(exist_ok=True,parents=True)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    note=root/"Ferry.md"
    note.write_text("# Ferry schedule\n\n## Crossing times\n\nThe first boat leaves North Pier at eight.\n\n"
                    "| Landing | Departure |\n| --- | --- |\n| North Pier | 8 am |\n| West Pier | 10 am |")
    for theme in ["light","dark"]:
        for side,exe,size in [("before",sys.argv[2],(1800,1640)),("after",sys.argv[1],(1720,1400))]:
            profile=root/(theme+side)
            profile.mkdir()
            (profile/"config").write_text(f"appearance={theme}\nautosave=false\n")
            shot=out/f"initial-{theme}-{side}.png"
            steps=root/"steps"
            steps.write_text(f"at Ferry\nshot {shot}\n")
            p=subprocess.run([exe,"--headless-drive",steps,note],env=dict(os.environ,HOME=str(root),
                SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
                capture_output=True,text=True,timeout=9)
            assert not p.returncode,p.stderr[-500:]
            assert Image.open(shot).size==size
print("Fresh launch pictures match both original and requested dimensions.")
