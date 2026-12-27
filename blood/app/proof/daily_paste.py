"""Exercise Paste as Markdown with the window driver's private HTML pasteboard."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from drive_cases import source

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave = false\n")
    note = root/"Note.md"
    note.write_text("Keep")
    steps = root/"steps"
    out = Path(os.environ.get("READING_PICTURES",root))
    out.mkdir(exist_ok=True, parents=True)
    board = 'html-board <p>Previous<br>1. text</p><p>Hello<a href="https://example.test"> world</a></p>'
    expected = "Previous  \n1\\. text\n\nHello [world](https://example.test)"
    steps.write_text("\n".join([f"open {note}", board, "menu 72", "in-read", source("Keep"), "menu 44",
        "menu 72", "review 1", "in-read", source("Keep"), "menu 44", "menu 51", "cmd a", "invoke 72",
        f"shot {out}/paste.png", source(expected), "menu 54", source("Keep"), "cmd q", "quit?"]))
    run = subprocess.run([sys.argv[1],"--window-drive",steps],env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),capture_output=True,text=True,timeout=15)
    if run.returncode: sys.exit(run.stderr)
    assert note.read_text()=="Keep"
print("Only the writable editor accepted private HTML")
