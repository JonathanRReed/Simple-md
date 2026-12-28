"""A refused login item must not swallow other preferences in the same edit."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"Crossing.md"
    note.write_text("Coast")
    profile=root/"profile"
    profile.mkdir()
    config=profile/"config"
    config.write_text("menu-bar-icon=true\nappearance=light\nautosave=false\n")
    state=profile/"state"
    state.write_text("window = 12 12 800 555\nzoom = 1.25\n")
    env=dict(os.environ,HOME=str(root),SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
             SIMPLEMD_BLOOD_DRAW="cpu")
    steps=root/"steps"
    ready=root/"ready.png"
    steps.write_text("\n".join(["handler 0 other","offer hide","click","login-refuse 1","login-state 0 0",
        f"shot {ready}","wait-for-writer","login-state 0 1","native-row 4 2 0 Dark","native-row 3 2 8 Source",
        "menu 24","native-row 4 1 0 Light","login-state 0 1",f"open {note}","typography 23 1.25",
        "window-size 800 555","menu 39","menu 7","quit?"]))
    with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stderr=subprocess.PIPE,text=True) as child:
        deadline=time.monotonic()+8
        while not ready.exists():
            assert child.poll() is None,child.stderr.read()
            assert time.monotonic()<deadline
            time.sleep(.01)
        new=root/"new"
        new.write_text("menu-bar-icon=true\nlaunch-at-login=true\nappearance=dark\nmode=source\nreading-font-size=23\nautosave=false\n")
        new.replace(config)
        (root/".writer-done").write_text("ok")
        _,err=child.communicate(timeout=12)
        assert child.returncode==0,err[-600:]
    assert "appearance=light" in config.read_text()
    for field in ("hide-default-offer = true",f"pin = {note}",f"recent = 0 32.0 {note}","zoom = 1.25"):
        assert field in state.read_text() and field.split()[0]+" =" not in config.read_text(),state.read_text()
    steps.write_text("handler 1 other\noffer hidden\nwindow-size 800 555\ntypography 23 1.25\n")
    p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=12)
    assert not p.returncode,p.stderr[-500:]
    assert note.read_text()=="Coast"
    print("Refused login, concurrent appearance, mode and size changes, later edit and relaunch passed.")
