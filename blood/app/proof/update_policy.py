"""Only the local release decision and daily timestamp. No transport."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.getenv("MAC_SLOT_HELD")
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    profile=root/"profile"
    profile.mkdir()
    steps=root/"steps"
    env=dict(os.environ,HOME=str(root),SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    def check(time,kind,decision,previous,config=""):
        (profile/"config").write_text(config)
        steps.write_text(f"update-check {time} {kind} {decision}\nmenu 7\nquit?")
        p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=10)
        assert not p.returncode,p.stderr[-500:]
        lines=[s for s in (profile/"state").read_text().splitlines() if s.startswith("last-update-check")]
        assert lines==([f"last-update-check = {previous}"] if previous else []),lines
        assert (profile/"config").read_text()==config
    check(100,"development","skip",0)
    check(100,"automatic","start",100)
    check(86499,"automatic","skip",100)
    check(86500,"automatic","skip",100,"auto-update=false")
    check(86500,"automatic","start",86500)
    check(86501,"manual","start",86501,"auto-update=false")
    print("Automatic preference, default, daily limit, manual exception and restart passed.")
