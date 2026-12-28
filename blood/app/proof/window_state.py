"""Keep editable preferences separate from saved window and zoom state."""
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
    note=root/"Pier.md"
    note.write_text("Pier")
    steps=root/"steps"
    config=home/"config"
    state=home/"state"
    config.write_text("zoom=2\nwindow=50 50 999 888\nsection=3\npin=/bogus\nrecent=0 0 /bogus\n")
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    steps.write_text(f"open {note}\ntypography 19 1\nwindow-size 860 700\nmenu 7\nquit?\n")
    res=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=9)
    assert not res.returncode,res.stderr[-500:]
    assert "bogus" not in state.read_text() and "section =" not in state.read_text()
    for frame,expected in [("12 34 800 555","800.0 555.0"),("0 0 900 820","900.0 820.0"),("0 0 420 320","420.0 320.0"),("0 0 301 301","860.0 700.0")]:
        state.write_text(f"zoom = 1.25\nwindow = {frame}\nsection = 1\n")
        steps.write_text(f"open {note}\ntypography 19 1.25\nwindow-size {expected}\nmenu 7\nquit?\n")
        res=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=9)
        assert not res.returncode,res.stderr[-500:]
        assert "section = 1" in state.read_text() and "bogus" not in state.read_text()
        if frame.startswith("12"):
            assert "window = 12.0 34.0 800.0 555.0" in state.read_text(),state.read_text()
    print("valid geometry, fallback, zoom and state isolation passed")
