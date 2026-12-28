"""Use the private text client for delimiter typing, undo and selection."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Example.md"
    note.write_text("a word b")
    steps = root/"steps"
    actions = [f"open {note}", "menu 51"]
    for left in "`*_~$[(x":
        right = {"[": "]", "(": ")"}.get(left, left)
        wanted = left+"word"+right if left!="x" else "x"
        actions += ["source-drag 2 6", "commit "+left, f"editor-value a {wanted} b"]
        if left == "*":
            actions += ["commit *", "editor-value a **word** b", "cmd z", "editor-value a *word* b"]
        actions += ["cmd z", "editor-value a word b"]
    actions += ["cmd-shift Z", "editor-value a x b", "cmd z", "cmd a", "cmd /",
                "editor-value <!-- a word b -->", "cmd z", "editor-value a word b"]
    actions += ["key 63235 0", "menu 71", "literal a", "matches 1 matches",
                "replace-one some", "menu 79", "editor-value some word b", "cmd z", "editor-value a word b"]
    repeated = root/"Repeated.md"
    repeated.write_text("one one one")
    actions += [f"open {repeated}", "menu 51", "cmd-option f", "literal one", "matches 3 matches",
                "menu 80", "carets 4,7", "replace-one two", "menu 79", "editor-value one two one",
                "cmd z", "editor-value one one one"]
    folded = root/"Sections.md"
    folded.write_text("---\ntitle: Ignore\n---\n\n# First\n\nFind this\n\n# Last\n\nEnd")
    actions += [f"open {folded}", "menu 51", "menu 190", "folded 3", "menu 14",
                "literal Find this", "matches 1 matches", "menu 80", "folded 2",
                "carets 32,41", "menu 79", "menu 191", "folded 0",
                "source-bytes ---␊title:␠Ignore␊---␊␊#␠First␊␊Find␠this␊␊#␠Last␊␊End"]
    steps.write_text("\n".join(actions))
    subprocess.run([sys.argv[1], "--window-drive", steps], check=True, timeout=18,
                   env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=tmp))
    assert note.read_text()=="a word b"
