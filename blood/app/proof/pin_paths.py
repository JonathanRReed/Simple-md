"""Check the restored pin inventory through Open Quickly without opening the paths."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    notes = [root/f"Pin{i:03}.md" for i in range(101)]
    for path in notes:
        path.write_text("Note")
    bad = ["relative.md", str(root/"a")+"\0hidden.md", notes[0]]
    (home/"state").write_text("".join(f"pin = {path}\n" for path in [*bad, *notes]))
    steps = root/"steps"
    steps.write_text("menu 35\nchoices "+"|".join(p.name for p in notes[:100])+"\n")
    subprocess.run([sys.argv[1], "--headless-drive", steps], check=True, timeout=10,
                   env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=tmp))
