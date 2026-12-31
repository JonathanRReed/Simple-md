"""Enter Edit from Read with an empty profile or an explicit mode."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Note.md"
    raw = "# Start\n\n"+"A **long** paragraph with a link to [home](#start). "*15
    note.write_text(raw)
    steps = root/"steps"
    for mode, expected in [("", "live-wrapped"), ("source", "source-layout 27.132 Menlo"),
                           ("live", "live-wrapped"), ("split", "divider 50")]:
        home = root/(mode or "default")
        home.mkdir()
        config = "autosave = false\nsource-line-numbers = true\ncode-font-family = Menlo\n"
        if mode:
            config += f"mode = {mode}\n"
        (home/"config").write_text(config)
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                   SIMPLEMD_BLOOD_DRAW="cpu")
        steps.write_text(f"open {note}\nsize 720 500\nin-read\nmenu 50\n{expected}\nmenu 50\nin-read")
        result = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env,
                                capture_output=True, text=True, timeout=15)
        assert result.returncode == 0, (mode, result.stderr)
        assert note.read_text()==raw
        # A new note opens the same way, from the start page and from the menu.
        words = "A **long** paragraph. "*20
        for new in ("welcome-action new\nclick", "menu 309", "menu 2"):
            steps.write_text(f"{new}\nsize 720 500\ntype {words}\n{expected}\nsource-bytes {words}".replace(" \n", "\n"))
            result = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env,
                                    capture_output=True, text=True, timeout=15)
            assert result.returncode == 0, (mode, new, result.stderr)
            # Nobody saved it, so the next start would bring it back.
            shutil.rmtree(root/".drafts")
print("Default, Source, Live and split modes passed, new notes too")
