"""Exercise the actual read timer with a withheld result and an incomplete reply."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()/"session-proof"
    home.mkdir()
    note=home/"Coast.md"
    note.write_text("Coast")
    for reason,title in [
        ("stalled-read","Could not open Late.md"),
        ("invalid-read","Late.md can't be opened"),
        ("stalled-prefix","Could not open Late.md"),
    ]:
        steps=home/"steps"
        steps.write_text(f"{reason}\ninfo-has {title}\nopen {note}\nat Coast\nsource-bytes Coast\n")
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,HOME=str(home),
            SIMPLEMD_BLOOD_HOME=str(home/reason),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu"),
            capture_output=True,text=True,timeout=8)
        assert not p.returncode,p.stderr[-600:]
        assert not (home/"Late.md").exists() and note.read_text()=="Coast"
    print("Warning, timeout, late result rejection, malformed reply and next open passed.")
