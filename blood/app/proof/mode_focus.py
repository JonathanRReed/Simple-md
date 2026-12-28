"""Run through tools/proofs. Check the window responder after dispatch settles."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"Pier.md"
    body="# Pier\n\n"+"Across the harbor. "*50
    note.write_text(body)
    actions=[f"open {note}", "resize {940, 620}", "in-read"]
    for key,index in [(124,1),(125,2),(124,3),(125,0),(123,3),(126,2),(115,0),(119,3),(115,0)]:
        actions.extend([f"mode-key {key}",f"mode-focus {index}",f"mode-contrast {index}",
            ["in-read","live-wrapped","divider 50","layout-options 1 0"][index]])
    steps=root/"steps"
    steps.write_text("\n".join(actions+["cmd q","quit?"]))
    result=subprocess.run([sys.argv[1],"--window-drive",steps],capture_output=True,text=True,timeout=15,
        env=dict(os.environ,SIMPLEMD_BLOOD_TEST_CONTRAST="1",SIMPLEMD_BLOOD_HOME=str(root/"home"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    if result.returncode: sys.exit(result.stderr)
    assert note.read_text()==body
