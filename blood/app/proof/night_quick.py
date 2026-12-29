"""Match an abbreviated home folder and filename with separate highlighted terms."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    home=root/"家"
    folder=home/"Trips"/"West"
    folder.mkdir(parents=True)
    note=folder/"Ferry.md"
    note.write_text("Boarding")
    profile=root/"profile"
    profile.mkdir()
    (profile/"state").write_text(f"recent = 0 0 {note}\n")
    steps=root/"steps"
    steps.write_text("menu 35\ntype West ferry\nchoices Ferry.md\nhints ~/Trips/West\n"
                     "info-has ~/Trips/West\nkey 13 0\nsource-bytes Boarding\n".replace("/",os.sep))
    run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
        HOME=str(home),SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
        capture_output=True,text=True,timeout=12)
    assert not run.returncode,run.stderr[-600:]
    assert note.read_text()=="Boarding"
    print("An abbreviated home parent still matched the folder term")
