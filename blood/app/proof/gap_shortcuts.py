"""Run via tools/proofs only. Exercise native menu key equivalents."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from drive_cases import source

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    home=Path(tmp).resolve()
    profile=home/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave=false\n")
    note=home/"Ferry.md"
    note.write_text("Ferry")
    steps=home/"steps"
    steps.write_text("\n".join([f"open {note}","menu 51","writing-select 0 5","cmd-control 3",source("### Ferry"),
        "cmd-control 5",source("##### Ferry"),"cmd-control 0",source("Ferry"),
        "cmd-option f","literal Ferry","matches 1 matches","replace-all Coast","menu 79",source("Coast"),
        "cmd z",source("Ferry"),"cmd quick","type Ferry","choices Ferry.md","key 27 0"]))
    p=subprocess.run([sys.argv[1],"--window-drive",steps],capture_output=True,text=True,timeout=12,
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(home)))
    if p.returncode: sys.exit(p.stderr[-600:])
    assert note.read_text()=="Ferry"
