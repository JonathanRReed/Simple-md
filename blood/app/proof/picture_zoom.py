"""Click a generated local picture and a diagram to switch scale twice."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from PIL import Image

assert os.getenv("MAC_SLOT_HELD")
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()/"session-proof"
    home.mkdir()
    Image.new("RGB",(160,80),"#223344").save(home/"Dock.png")
    note=home/"Trip.md"
    note.write_text("![Dock](Dock.png)\n")
    steps=home/"steps"
    steps.write_text(f"open {note}\nsize 900 640\nreader-idle\nmenu 49\npicture Dock.png\npicture-zoom 0\nto 450 320\nclick\npicture-zoom 100\nclick\npicture-zoom 0\nkey 27 0\npicture closed\n")
    p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,HOME=str(home),
        SIMPLEMD_BLOOD_HOME=str(home/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(home),SIMPLEMD_BLOOD_DRAW="cpu"),
        capture_output=True,text=True,timeout=8)
    assert not p.returncode,p.stderr[-500:]
subprocess.run(["app/proof/chart",sys.argv[1]],check=True,timeout=12)
print("Photo and diagram clicks switched between fit and actual size.")
