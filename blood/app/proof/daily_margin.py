"""Check the visible Source row reached from the native search panel."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Path.md"
    raw = "\n".join("Ferry" if i in (40,150) else f"Row {i}" for i in range(220))
    note.write_text(raw)
    out = Path(os.environ.get("READING_PICTURES",root))
    out.mkdir(exist_ok=True, parents=True)
    steps = root/"steps"
    actions = [f"open {note}", "menu 51", "cmd f", "literal Ferry", "matches 2 matches",
               "menu 80", f"shot {out}/margin.png.page.png", f"frame-picture {out}/margin.png",
               "search-margin 150", "menu 81", "search-margin 40", "menu 79", "cmd q", "quit?"]
    steps.write_text("\n".join(actions))
    run = subprocess.run([sys.argv[1], "--window-drive", steps],capture_output=True,text=True,timeout=18,
                        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    if run.returncode: sys.exit(run.stderr)
    assert note.read_text()==raw
print("Both matches have at least 64 points above and below the row")
