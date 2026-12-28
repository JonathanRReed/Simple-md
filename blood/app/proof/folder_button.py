"""The folder button is for saved notes without an open sidebar."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.getenv("MAC_SLOT_HELD")
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    note=root/"Ferry.md"
    note.write_text("Coast")
    (root/"Pier.md").write_text("Harbor")
    steps=root/"steps"
    for config in ("true","false"):
        home=root/("."+config)
        home.mkdir()
        (home/"config").write_text(f"folder-files={config}\nautosave=false\n")
        actions=["folder-button hidden",f"open {note}"]
        if config=="true":
            actions+=["folder-button shown","menu 37","choices Ferry.md|Pier.md","key 27 0",
                      "menu 194","folder-button hidden","menu 194","folder-button shown",
                      "menu 34","folder-button hidden","menu 34","folder-button shown"]
        else: actions+=["folder-button hidden"]
        steps.write_text("\n".join(actions))
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],capture_output=True,text=True,timeout=10,env=dict(
            os.environ,HOME=str(root),SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"))
        assert not p.returncode,p.stderr[-400:]
    print("Folder button, sidebar, outline and opt-out passed.")
