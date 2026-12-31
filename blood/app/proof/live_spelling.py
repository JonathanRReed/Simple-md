"""The visible spelling mark must survive switching views and revealing Markdown."""
from pathlib import Path
from PIL import Image
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()/"session-proof"
    root.mkdir()
    profile = root/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave=false\nspellcheck=true\nappearance=light\n")
    note = root/"Words.md"
    raw = "The **qzxvvqzxvv** bird.\n\nEnd."
    note.write_text(raw)

    def red(path):
        with Image.open(path) as im:
            return sum(n for n, (r,g,b) in im.convert("RGB").getcolors(im.width * im.height)
                       if r > g + 60 and r > b + 60)

    missing = []
    for name, mode, caret in [("source", 51, 0), ("split", 84, 0), ("live", 59, len(raw)), ("revealed", 59, 8)]:
        steps = root/"steps"
        steps.write_text("\n".join([f"open {note}", f"menu {mode}", f"writing-select {caret} {caret}",
            "caret-phase off", f"shot {root}/before.png", "spelling-pass", "spelling-range 6 16",
            f"shot {root}/after.png", "writing-select 6 16", "type blue", f"shot {root}/edited.png", "menu 54"]))
        run = subprocess.run([sys.argv[1], "--headless-drive", steps], env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu"),
            text=True, capture_output=True, timeout=12)
        assert not run.returncode, (name, run.stderr[-500:])
        if red(root/"after.png") < red(root/"before.png")+10:
            missing.append(name)
        if mode == 59:
            assert red(root/"edited.png") <= red(root/"before.png")+2, name
    assert note.read_text() == raw
    assert not missing, missing
    print("Spelling marks appeared in Source, Split and both Live rows.")
