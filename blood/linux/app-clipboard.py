"""Pass HTML and PNG through other X11 clients using disposable notes."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ["SIMPLEMD_XVFB"] == "1"
def call(*args, **kw):
    return subprocess.check_output(args, timeout=5, **kw)
def key(*keys):
    call("xdotool", "key", "--delay", "60", *keys)
    time.sleep(.2)
def write(fmt, data):
    subprocess.run(["xclip", "-selection", "clipboard", "-t", fmt], input=data,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True, timeout=4)
    time.sleep(.1)
def read(fmt):
    return call("xclip", "-selection", "clipboard", "-o", "-t", fmt)

with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    note=root/"Ferry.md"
    note.write_text("# Ferry\n\nA **bold** word.")
    home=root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave=false\n")
    env=dict(os.environ, HOME=str(home), SIMPLEMD_BLOOD_HOME=str(home))
    proc=subprocess.Popen([sys.argv[1], note],env=env)
    try:
        wid=call("xdotool","search","--onlyvisible","--sync","--name","SimpleMD Blood").splitlines()[0]
        call("xdotool","windowfocus","--sync",wid)
        time.sleep(.4)
        key("ctrl+a","ctrl+c")
        assert b"bold" in read("UTF8_STRING")
        html=read("text/html")
        assert b"<strong>bold</strong>" in html,html[:180]
        key("ctrl+alt+3","ctrl+a")
        write("text/html",b"<p>Harbor <strong>walk</strong></p>")
        key("ctrl+v","ctrl+a","ctrl+c")
        pasted=read("UTF8_STRING")
        assert pasted==b"Harbor **walk**",pasted
        image=Path("spikes/page/moon.png").read_bytes()
        write("image/png",image)
        key("ctrl+v","ctrl+a","ctrl+c")
        link=read("UTF8_STRING").decode()
        assert link.startswith("![](assets/Ferry-") and (root/link[4:-1]).read_bytes()==image,link[:120]
        assert note.read_text()=="# Ferry\n\nA **bold** word."
        print("HTML out with a plain fallback, HTML in, PNG paste, saved attachment and untouched note passed")
    finally:
        proc.terminate()
        proc.wait(4)
