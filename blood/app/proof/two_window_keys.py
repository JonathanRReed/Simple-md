"""Run through tools/proofs APP two_window_keys.py, or by blood-keys.yml on GitHub.

Two windows are open and one of them gets Command A and three letters, all waiting before Blood looks.
The letters must replace the note. If the other window's check hands out the first letter, that letter
is typed before the selection is made and then replaced, so the note ends up without it.
Then letters and Command with Up and Down wait together: each letter must go where the cursor was sent before it.
The drive's windows stay behind other apps and the keys go to this process only."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
CODES = dict(x=7, y=16, z=6, b=11, c=8, d=2, s=1, u=32, n=45)
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp).resolve()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave=false\n")
    notes = [root/"First.md", root/"Second.md"]
    actions = []
    for note in notes:
        note.write_text("start")
        actions += [f"open {note}", "menu 51", "editor-value start"]
    actions += ["menu 104", "tabs windows 2"]
    for note in notes:
        actions += [f"open {note}", f"shown {note}"]
        for word in ("xyz", "bcd", "sun"):
            keys = " ".join(f"{CODES[letter]}:{letter}" for letter in word)
            # Save before comparing, so a failure can show the note.
            actions += [f"keys 0:a:cmd {keys}", *["pause"]*4, "cmd s", f"source-bytes {word}"]
        actions += ["keys 126:\uf700:cmd 6:z 11:b 125:\uf701:cmd 7:x 8:c 126:\uf700:cmd 2:d", *["pause"]*4, "cmd s",
                    "source-bytes dzbsunxc"]
    steps = root/"steps"
    steps.write_text("\n".join([*actions, "cmd q", "quit?"]), encoding="utf-8")
    run = subprocess.run([sys.argv[1], "--window-drive", steps], capture_output=True, text=True, timeout=30,
        env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    got = [note.read_text() for note in notes]
    if run.returncode or got != ["dzbsunxc"]*2:
        sys.exit(f"{run.stderr[-500:]}\nThe notes are {got}")
