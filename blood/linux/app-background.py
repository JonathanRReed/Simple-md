"""An explicit new window wakes the hidden process on the same session bus."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ["SIMPLEMD_XVFB"]=="1" and os.environ["DBUS_SESSION_BUS_ADDRESS"]
with tempfile.TemporaryDirectory() as tmp:
    env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(Path(tmp)/"home"))
    app=subprocess.Popen([sys.argv[1],"--background"],env=env)
    try:
        time.sleep(.7)
        assert app.poll() is None
        query=["xdotool","search","--onlyvisible","--name","SimpleMD Blood"]
        assert subprocess.run(query,capture_output=True).returncode==1
        subprocess.run([sys.argv[1],"--new-window"],env=env,check=True,timeout=6)
        time.sleep(.5)
        ids=subprocess.check_output(query).splitlines()
        assert len(ids)==1 and int(subprocess.check_output(["xdotool","getwindowpid",ids[0]]))==app.pid
        print("New window woke the background process")
    finally:
        app.terminate()
        app.wait(4)


# An app started with a document must also accept a subsequent New Window.
with tempfile.TemporaryDirectory() as tmp:
    note=Path(tmp)/"Map.md"
    note.write_text("# Map")
    env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(Path(tmp)/"home"))
    app=subprocess.Popen([sys.argv[1],note],env=env)
    try:
        query=["xdotool","search","--onlyvisible","--pid",str(app.pid)]
        subprocess.check_output(["xdotool","search","--sync","--onlyvisible","--name","Map"],timeout=6)
        subprocess.run([sys.argv[1],"--new-window"],env=env,check=True,timeout=6)
        deadline=time.monotonic()+5
        while len(subprocess.check_output(query).splitlines())!=2:
            assert time.monotonic()<deadline
            time.sleep(.05)
        print("The original reader owns both windows")
    finally:
        app.terminate()
        app.wait(4)
