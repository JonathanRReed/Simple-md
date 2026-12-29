"""Invoke NSMenu actions. Keep the status item and system panel off screen."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    files=["Ferry.md","Bad.md","Route.markdown","Walk.mdown","Bay.mkd","Trip.mdx","Last.txt"]
    for name in files:
        (root/name).write_bytes(b"\x00" if name=="Bad.md" else name.encode())
    def run(name,actions):
        dest=root/name
        dest.mkdir()
        (dest/"config").write_text("menu-bar-icon=true\nautosave=false\n")
        steps=root/"steps"
        steps.write_text("\n".join(actions))
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],capture_output=True,text=True,timeout=14,env=dict(
            os.environ,HOME=str(root),SIMPLEMD_BLOOD_HOME=str(dest),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
            SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_BLOOD_TEST_PANEL="\n".join(files)))
        assert not p.returncode,(name,p.stderr[-600:])
        return (dest/"config").read_text()
    config=run("settings",["handler 0 other","native-pick 2 0 97 Settings…","handler-calls query .md 5000",
              "native-pick 3 2 8 Source","native-row 3 2 8 Source",
              "native-pick 4 2 0 Dark","native-row 4 2 0 Dark","native-pick 2 8 311 Launch at Login","login-state 1 1"])
    assert "mode = source" in config and "appearance = dark" in config and "launch-at-login = true" in config
    run("open",["native-pick 2 3 1 Open…","source-bytes Last.txt","menu 194","choices "+"|".join(files),
                "menu 194","menu 108","source-bytes Ferry.md","menu 110","source-bytes Route.markdown"])
    run("new",["native-pick 2 2 3 New File","carets 0,0","type Shore","source-bytes Shore","menu 54"])
    print("Tray actions, selected preferences and multiple Open results after a failed read passed.")
