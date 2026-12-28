"""Use Finder-style orders with generated unreadable and over-limit sources."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()/"session-proof"
    home.mkdir()
    note=home/"Next.md"
    note.write_text("Harbor")
    steps=home/"steps"
    for key,reason in (("Huge","is too large"),("Denied","can't be read")):
        first=home/(key+".md")
        with first.open("wb") as f:
            f.write(b"Do not present this preview")
            if key=="Huge":
                f.truncate(67_108_865)
        if key=="Denied": first.chmod(0)
        try:
            steps.write_text(f"open-failure OK\ninfo-has {first.name} {reason}\nopen {note}\nsource-bytes Harbor\n")
            p=subprocess.run([sys.argv[1],"--headless-drive",steps],capture_output=True,text=True,timeout=10,env=dict(
                os.environ,HOME=str(home),SIMPLEMD_BLOOD_HOME=str(home/key),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),
                SIMPLEMD_BLOOD_TEST_OPEN=str(first),SIMPLEMD_BLOOD_DRAW="cpu"))
            assert not p.returncode,(key,p.stderr[-600:])
        finally:
            if key=="Denied": first.chmod(0o600)
    print("Launch errors reached the ordinary open UI and the next file opened.")
