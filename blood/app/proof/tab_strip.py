"""Exercise the native tab strip with generated files and no changes to their contents."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as folder:
    base=Path(folder).resolve()
    out=Path(os.environ.get("READING_PICTURES",base))
    out.mkdir(exist_ok=True,parents=True)
    files=[base/f"{i}/Plans/Day/Crossing schedule.md" for i in range(10)]
    for note in files:
        note.parent.mkdir(parents=True)
        note.write_text("# North pier\n\nThe ferry returns at noon.")
    steps=base/"steps"
    commands=f"""open {files[0]}
open {files[1]}
tabs geometry
tabs name Crossing schedule.md — 0/Plans/Day
tabs name Crossing schedule.md — 1/Plans/Day
cmd 1
menu 39
"""
    commands+="".join(f"open {note}\n" for note in files[2:])
    steps.write_text(commands+f"""resize {{740, 460}}
shown {files[-1]}
tabs ax 9
tabs geometry
tabs pin
tabs tooltip
shot {out}/tabs.png.page.png
frame-picture {out}/tabs.png
tabs captions
cmd 1
tabs press 1
shown {files[1]}
tabs scroll
tabs pin
menu 189
key 63275 0
key 13 0
shown {files[-1]}
tabs geometry
menu 188
shown {files[1]}
""")
    subprocess.run([sys.argv[1],"--window-drive",steps],check=True,timeout=15,
                   env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(base/"profile")))
