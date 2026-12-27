"""Clear recents while the welcome page is on screen and reopen the profile."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    note=root/"Ferry.md"
    note.write_text("First crossing")
    (home/"state").write_text(f"recent = 0 0 {note}\n")
    steps=root/"steps"
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    for actions in ("welcome Ferry.md\nmenu 6\nwelcome","welcome"):
        steps.write_text(actions+"\nmenu 7\nquit?\n")
        res=subprocess.run([sys.argv[1],"--headless-drive",steps],capture_output=True,text=True,env=env,timeout=8)
        assert not res.returncode,res.stderr[-500:]
        assert "recent =" not in (home/"state").read_text()
        assert note.read_text()=="First crossing"
    print("Clear Menu removed visible history immediately and on restart")
