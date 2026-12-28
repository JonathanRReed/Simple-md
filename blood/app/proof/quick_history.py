"""Measure the first frame before collecting results. Search a closed recent path."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    repo=root/"PrivateParent"/"Notes"
    repo.mkdir(parents=True)
    env=dict(os.environ,HOME=str(root),GIT_CONFIG_GLOBAL="/dev/null",GIT_CONFIG_NOSYSTEM="1",
             SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_DRAW="cpu")
    subprocess.run(["git","init","--quiet","--template="],cwd=repo,env=env,check=True)
    note=repo/"Ferry.md"
    note.write_text("Lake")
    closed=repo/"Closed.md"
    closed.write_text("Shore")
    (root/"profile").mkdir()
    (root/"profile/state").write_text(f"recent = 0 0 {closed}\n")
    steps=root/"steps"
    steps.write_text("\n".join([f"open {note}","menu 35","choices Ferry.md|Closed.md",
        "quick-pending zzzzqq","choices","picker-label No matching files","key 27 0","menu 35",
        "type PrivateParent","choices","picker-label No matching files","key 27 0","menu 35",
        "type Closed","choices Closed.md","key 13 0","source-bytes Shore","menu 194","choices Ferry.md|Closed.md"]))
    p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=12)
    assert not p.returncode,p.stderr[-500:]
    print("Searching, repository-relative recent path, no match and reopen passed.")
