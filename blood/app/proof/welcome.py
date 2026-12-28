"""Activate New on the welcome page using the rendered button's bounds."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    steps=root/"steps"
    modifier = "Ctrl+" if sys.platform == "linux" else "⌘"
    steps.write_text(f"""info-has Drop a Markdown file
info-has {modifier}N
info-has {modifier}O
shot {Path.cwd()}/build/welcome.png
welcome-action new
click
carets 0,0
say
""")
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,timeout=8,capture_output=True,text=True)
    assert run.returncode==0 and "ready true" in run.stderr,run.stderr[-600:]
    print("welcome keys, file-drop hint and New passed")
