"""Reopen a clean note in a fresh process after each change to the Read pattern toggle."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"message.md"
    note.write_text("cat cut c.t")
    profile = root/"profile"
    profile.mkdir()
    steps = root/"steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")

    def launch(expected, toggle=False):
        actions = [f"open {note}", "menu 14", "type c.t", f"match {expected} 0"]
        if toggle:
            actions.extend(["menu 87", f"match {4-expected} 0"])
        steps.write_text("\n".join([*actions, "menu 7", "quit?"]))
        result = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env,
                                text=True, capture_output=True, timeout=15)
        assert result.returncode == 0, (expected, result.stderr)
        assert note.read_text() == "cat cut c.t"

    launch(1, True)
    launch(3, True)
    launch(1)
print("Pattern mode restored on and off in separate processes")
