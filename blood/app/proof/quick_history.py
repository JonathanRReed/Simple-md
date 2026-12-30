"""Measure the first frame before collecting results. Search a closed recent path."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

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

    # No availability wait. Keep a recent path through the first frame and
    # a 380 ms idle period, even though its parent directory is still absent.
    later=root/"Not mounted"/"Later.md"
    (root/"profile/state").write_text(f"recent = 0 0 {later}\n")
    marker=root/"listed.png"
    steps.write_text("\n".join([f"open {note}","first-picker 35 Later.md","choices Ferry.md|Later.md",
        "reader-idle","choices Ferry.md|Later.md","type Later","choices Later.md",
        f"shot {marker}","reader-idle","key 13 0","source-bytes Arrived"]))
    with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stderr=subprocess.PIPE) as run:
        end=time.monotonic()+15
        while not marker.exists():
            assert run.poll() is None,run.stderr.read()
            assert time.monotonic()<end
            time.sleep(.005)
        later.parent.mkdir()
        later.write_text("Arrived")
        assert run.wait(timeout=12)==0,run.stderr.read()
    print("Recent path listed before its directory existed and opened once available.")

    # An absent leaf under a reachable parent is a deletion. Losing
    # access to the parent should keep the row available for a retry.
    closed.unlink()
    offline=root/"Disconnected"/"Archive.md"
    (root/"profile/state").write_text(f"recent = 0 0 {closed}\nrecent = 0 0 {offline}\n")
    steps.write_text("\n".join([f"open {note}","first-picker 35 Ferry.md","reader-idle",
        "choices Ferry.md|Archive.md","picker-label Unavailable","type Closed","choices",
        "key 27 0","menu 35","reader-idle","type Archive","choices Archive.md","picker-label Unavailable"]))
    p=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=12)
    assert not p.returncode,p.stderr[-500:]
    print("Deleted file filtered. Unavailable parent retained with a label.")
