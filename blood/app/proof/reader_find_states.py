"""The reader owns its own Find buttons. AppKit owns Find and Replace in the editor."""
from pathlib import Path
from PIL import Image, ImageChops
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()/"session-proof"
    root.mkdir()
    note = root/"Trip.md"
    note.write_text("boat BOAT boat")
    for mode in ("light", "dark"):
        for high in (False, True):
            home = root/f"{mode}-{high}"
            home.mkdir()
            (home/"config").write_text(f"appearance={mode}\nautosave=false\n")
            (home/"state").write_text("window = 0 0 620 450\n")
            env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                       SIMPLEMD_BLOOD_TEST_REDUCE="1", SIMPLEMD_BLOOD_DRAW="cpu")
            if high:
                env["SIMPLEMD_BLOOD_TEST_CONTRAST"] = "1"
            def shot(name):
                return f"shot {home}/{name}.png"
            steps = root/"steps"
            steps.write_text("\n".join([f"open {note}", "menu 14", "find-focus 1", shot("empty"),
                "to 568 20", shot("disabled"), "click", "type boat", "match 3 0", shot("over"),
                "to 400 20", shot("ready"), "find-case", "pointer-down", shot("hold"),
                "pointer-up", "match 2 0", shot("on"), "to 400 20", shot("away"),
                "to 568 20", "click", "match 2 1", "key 27 0", "find-focus 0"]))
            run = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env, capture_output=True,
                                 text=True, timeout=10)
            assert not run.returncode, run.stderr[-500:]
            def button(name, x):
                return Image.open(home/f"{name}.png").convert("RGB").crop((2*x,16,2*(x+24),64))
            def different(a, b, x):
                return ImageChops.difference(button(a,x),button(b,x)).getbbox()
            assert not different("empty","disabled",556)
            assert different("empty","ready",556) and different("over","ready",556)
            assert different("hold","on",504) and different("ready","away",504)
print("Read Find focus, disabled arrows, hover, held press and match case passed")
