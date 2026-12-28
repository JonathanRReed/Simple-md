"""Run through tools/proofs. Read the app's own AppKit accessibility nodes."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Time.md"
    note.write_text("- [ ] Check **pier**\n- [x] Board\n\n| Pier | Time |\n|---|---|\n| South | 2 |\n| North | 1 |")
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave=false\n")
    steps = root/"steps"
    steps.write_text(f"""open {note}
menu 85
key 63233 0
tree
key 13 0
tree
at-column 1
click
tree
press-checkbox Check pier
in-read
ax-task Check pier
tree
press-checkbox Check pier
in-read
ax-task Check pier
tree
menu 41
choices [ ] Check **pier**|[x] Board
ax-choice [ ] Check **pier**
key 63233 0
ax-choice [x] Board
key 27 0
menu 194
tree
menu 194
menu 51
key 63232 1
menu 36
type Outline
choices Outline
key 27 0
carets 0,0
type Z
carets 1,1
menu 54
panel discard
cmd q
quit?
""")
    run = subprocess.run([sys.argv[1],"--window-drive",steps],capture_output=True,text=True,
                         env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),
                                  SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),timeout=15)
    assert run.returncode==0, run.stderr[-500:]
    states = [line for line in run.stderr.splitlines() if line.startswith("AXCheckBox ") and line.endswith(" Check pier")]
    # Trees three to five surround the two presses.
    assert states[2:5]==[f"AXCheckBox 0 {value} Check pier" for value in (0,1,0)], states
    assert note.read_text().startswith("- [ ] Check")
    for label in ["AXRow 0 Time","AXCell 0 Time, ascending","AXCell 0 Time, descending",
                  "AXCheckBox 0 0 Check pier","AXCheckBox 0 1 Board"]:
        assert label in run.stderr.splitlines(), (label,run.stderr[-400:])
    assert any("Filter tabs" in line for line in run.stderr.splitlines()), run.stderr[-900:]
