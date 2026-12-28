"""Use installed IBus engines with a new profile, private bus and Xvfb."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ["SIMPLEMD_XVFB"]=="1" and os.environ["DBUS_SESSION_BUS_ADDRESS"]

def call(*args):
    return subprocess.check_output(args, timeout=10)

def keys(*args):
    call("xdotool","key","--delay","135",*args)
    time.sleep(.35)

with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    os.environ.update(HOME=folder,XDG_RUNTIME_DIR=folder,LANG="C.UTF-8",GTK_IM_MODULE="ibus",
                      XMODIFIERS="@im=ibus",SIMPLEMD_BLOOD_HOME=str(root/"profile"))
    note=root/"Test.md"
    note.write_text("Harbor")
    daemon=subprocess.Popen(["ibus-daemon","--xim","--panel","disable"])
    time.sleep(2)
    app=subprocess.Popen([sys.argv[1],note])
    try:
        wid=call("xdotool","search","--onlyvisible","--sync","--name","SimpleMD Blood").splitlines()[0]
        call("xdotool","windowfocus",wid)
        time.sleep(.5)
        keys("ctrl+alt+3")
        for engine,strokes,expected in [
            ("libpinyin",[*"nihao","space"],"你好"),
            ("mozc-jp",["Hiragana_Katakana",*"nihon","space","Return"],"日本")]:
            subprocess.run(["ibus","engine",engine],timeout=12)  # Verify the active engine below.
            time.sleep(.7)
            assert call("ibus","engine").strip().decode()==engine
            keys("ctrl+a")
            keys(*strokes)
            keys("ctrl+a","ctrl+c")
            text=call("xclip","-selection","clipboard","-o").decode()
            print(engine,repr(text),flush=True)
            assert text==expected
            keys("ctrl+z","ctrl+a","ctrl+c")
            assert call("xclip","-selection","clipboard","-o")==b"Harbor"
        assert note.read_text()=="Harbor"
    finally:
        app.terminate()
        app.wait(4)
        daemon.terminate()
        daemon.wait(5)
