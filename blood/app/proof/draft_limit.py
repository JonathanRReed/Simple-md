"""Check that the editor explains both recovery limits and preserves the oldest draft."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
for count in (64,1):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp)
        note = root/"base.md"
        note.write_bytes(b"original")
        steps = root/"steps"
        steps.write_text(f"open {note}\nsay\nwait-for-writer\nmenu 51\nsay\nmenu 7\nquit?\n")
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
        logs = root/".drafts"
        with subprocess.Popen([exe,"--headless-drive",steps],env=env,stderr=subprocess.PIPE,text=True) as app:
            try:
                for line in app.stderr:
                    if line.startswith("windows "):
                        for i in range(count):
                            p=logs/f"draft-{i}.smd"
                            with p.open("wb") as f:
                                f.write(b"unsaved")
                                if count==1: f.truncate(512*1024**2)
                        (root/".writer-done").touch()
                        break
                log=app.communicate(timeout=10)[1]
                assert app.returncode==0 and "64 drafts or 512 MiB" in log,log
            finally:
                if app.poll() is None: app.kill()
        assert len(list(logs.glob("*.smd")))==count
        with (logs/"draft-0.smd").open("rb") as first: assert first.read(7)==b"unsaved"
        assert note.read_bytes()==b"original"
        print(count,"preserved")
