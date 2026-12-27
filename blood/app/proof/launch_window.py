"""Native welcome controls, never a real file picker or external application."""
from pathlib import Path
import os
import sys
import subprocess
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    note=root/"Pier.md"
    note.write_text("North pier")
    steps=root/"steps"
    def drive(actions):
        steps.write_text(actions+"\ncmd q\nquit?\n")
        res=subprocess.run([sys.argv[1],"--window-drive",steps],env=env,timeout=14,capture_output=True,text=True)
        assert res.returncode==0,res.stderr[-500:]
        return res.stderr
    drive(f"""info-has Drop a Markdown file
info-has ⌘N
info-has ⌘O
panel {note}
welcome-action open
click
front-file Pier.md
in-read
close""")
    drive("""welcome Pier.md
menu 6
welcome
welcome-action new
click
carets 0,0""")
    assert note.read_text()=="North pier"
    assert "recent =" not in (root/"profile"/"state").read_text()
