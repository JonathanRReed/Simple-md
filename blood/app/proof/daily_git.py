"""Git message names override Source layout preferences without affecting notes."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\nsource-wrap = false\nsource-line-numbers = true\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    body = "# Heading **bold** [link](dest) "+"word "*40
    steps = root/"steps"
    for name in ["COMMIT_EDITMSG", "MERGE_MSG", "SQUASH_MSG", "TAG_EDITMSG", "NOTES_EDITMSG",
                 "COMMIT_EDITMSG.md"]:
        note = root/name
        note.write_text(body)
        steps.write_text(f"open {note}\nsize 500 480\nmenu 51\nplain-source\nmenu 59\nplain-source\n")
        run = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env, capture_output=True,
                             text=True, timeout=15)
        if name.endswith(".md"):
            assert run.returncode == 1 and "FAILED plain-source" in run.stderr, run.stderr
        else:
            assert run.returncode == 0, (name, run.stderr)
        assert note.read_text() == body
print("Five Git filenames and Markdown control passed")
