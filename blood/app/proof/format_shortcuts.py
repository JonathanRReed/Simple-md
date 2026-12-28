"""Run through tools/proofs. Exercise actual key equivalents with a selected word."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp).resolve()
    home = root / "profile"
    home.mkdir()
    (home / "config").write_text("autosave = false\n")
    note = root / "Heading.md"
    note.write_text("Keep")
    steps = root / "steps"
    actions = [f"open {note}", "menu 51"]
    for command, mark in [("cmd b", "**"), ("cmd i", "*"), ("cmd-shift X", "~~")]:
        actions += ["cmd a", command, f"editor-value {mark}Keep{mark}", command, "editor-value Keep"]
    for level in range(1, 7):
        actions += ["cmd a", f"cmd-control {level}", f"editor-value {'#'*level} Keep",
                    "cmd-control 0", "editor-value Keep"]
    # Toggling back creates another history entry. Redo restores its text,
    # while the saved undo position is still at the beginning of the history.
    actions += ["cmd z", "editor-value ###### Keep", "cmd-shift Z", "editor-value Keep", "state", "panel discard"]
    steps.write_text("\n".join([*actions, "cmd q", "quit?"]))
    result = subprocess.run([sys.argv[1], "--window-drive", steps], capture_output=True, text=True,
        timeout=18, env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    if result.returncode:
        sys.exit(result.stderr)
    assert note.read_text() == "Keep"
