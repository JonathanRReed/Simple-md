"""Check the selected document after each key without an AppKit window."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as folder:
    base=Path(folder).resolve()
    files=[base/(name+".md") for name in ["North","Lake","Crossing"]]
    for note in files:
        note.write_text(note.stem)
    steps=base/"steps"
    steps.write_text("".join(f"open {note}\n" for note in files)+"""source-bytes Crossing
menu 188
source-bytes Lake
menu 188
source-bytes Crossing
menu 102
source-bytes North
menu 103
source-bytes Crossing
menu 189
key 63235 0
source-bytes Crossing
key 13 0
source-bytes North
menu 189
key 63234 0
key 32 0
source-bytes Crossing
menu 189
key 63273 0
key 13 0
source-bytes North
menu 189
key 63275 0
key 27 0
source-bytes North
menu 189
key 63275 0
key 13 0
source-bytes Crossing
menu 189
key 63234 0
key 127 0
menu 103
source-bytes North
""")
    subprocess.run([sys.argv[1],"--headless-drive",steps],check=True,timeout=10,
                   env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(base/"profile")))
