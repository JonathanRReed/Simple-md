"""Synchronize a config replacement with a live headless reader."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    note=root/"Pier.md"
    note.write_text("Pier")
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    steps=root/"steps"
    config=home/"config"
    for healthy in (False,True):
        if healthy:
            config.write_text("reading-font-size=21\n")
        else:
            config.mkdir()
        marker=root/"ready.png"
        done=root/".writer-done"
        actions="reader-idle\n"* (1 if healthy else 6)
        steps.write_text(f"""open {note}
typography {21 if healthy else 19} 1
config-watch {'healthy' if healthy else 'retry'}
shot {marker}
wait-for-writer
{actions}typography 24 1
config-watch healthy
say
""")
        with subprocess.Popen([sys.argv[1],"--headless-drive",steps],env=env,stderr=subprocess.PIPE,text=True) as proc:
            end=time.monotonic()+7
            while not marker.exists():
                assert proc.poll() is None and time.monotonic()<end,proc.stderr.read()[-400:]
                time.sleep(.01)
            if not healthy:
                config.rmdir()
            staged=root/"new"
            staged.write_text("reading-font-size=24\nzoom=3\nwindow=0 0 1 1\n")
            staged.replace(config)
            done.touch()
            log=proc.communicate(timeout=10)[1]
            assert proc.returncode==0,log[-500:]
        marker.unlink()
        done.unlink()
        assert config.read_text().endswith("zoom=3\nwindow=0 0 1 1\n")
        print("atomic edit" if healthy else "startup outage and recovery","passed")
