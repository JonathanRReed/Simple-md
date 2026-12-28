"""Only through tools/proofs. Verify native shortcut routing, with keyboard focus in the filter."""
from pathlib import Path
import os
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
    note = root/"Test.md"
    raw = "Keep"
    note.write_text(raw)
    steps = root/"steps"
    actions = [f"open {note}", "menu 51", "cmd a", "carets 0,4", "cmd P", "type Bold", "choices Bold",
               "menu-check 62 0 0 0 Bold", "menu-check 99 0 0 0 Toggle Comment",
               "menu-check 67 0 0 0 Toggle Task", "menu-check 57 1 0 0 Cut",
               "cmd b", source(raw), "choices Bold", "cmd a", "cmd x", "picker-query",
               "cmd z", "picker-query Bold", "key 27 0", "menu-check 62 1 0 0 Bold",
               "carets 0,4", source(raw), "cmd q", "quit?"]
    steps.write_text("\n".join(actions))
    result = subprocess.run([sys.argv[1], "--window-drive", steps], capture_output=True, text=True, timeout=15,
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    if result.returncode:
        sys.exit(result.stderr)
    assert note.read_text() == raw
