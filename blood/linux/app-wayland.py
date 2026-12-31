"""Open under Weston without an X display. Read and act through AT-SPI."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import pyatspi as at

assert os.environ["DBUS_SESSION_BUS_ADDRESS"]

def find(name):
    def walk(parent):
        for node in parent:
            if node.name==name:
                return node
            child=walk(node)
            if child:
                return child
    for _ in range(40):
        obj=walk(at.Registry.getDesktop(0))
        if obj:
            return obj
        time.sleep(.12)
    raise AssertionError(name)

with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    env=dict(os.environ,HOME=folder,XDG_RUNTIME_DIR=folder,GDK_BACKEND="wayland",
             SIMPLEMD_BLOOD_HOME=str(root/"profile"),WAYLAND_DISPLAY="private-0")
    env.pop("DISPLAY",None)
    nested=os.environ.get("SIMPLEMD_XVFB")=="1"
    compositor=dict(env)
    if nested:
        compositor["DISPLAY"]=os.environ["DISPLAY"]
    display=subprocess.Popen(["weston","--backend=x11" if nested else "--backend=headless","--socket=private-0","--width=1600","--height=1000",
                              "--idle-time=0","--log="+folder+"/weston.log"],env=compositor)
    try:
        for _ in range(50):
            if (root/"private-0").exists(): break
            time.sleep(.08)
        assert (root/"private-0").exists(),(root/"weston.log").read_text()[-500:]
        (root/"profile").mkdir()
        (root/"profile"/"state").write_text("window = 600 450 2100 1600\n")
        note=root/"Landing.md"
        note.write_text("# Landing\n\nA small boat.")
        proc=subprocess.Popen([sys.argv[1],note],env=env)
        try:
            assert find("Landing").getRoleName()=="heading"
            assert "A small boat." in find("Markdown").queryText().getText(0,-1)
            # GTK draws the title bar and borders inside a Wayland window.
            frame=find("Markdown")
            while frame.parent and frame.parent.getRoleName()!="application":
                frame=frame.parent
            for _ in range(40):
                w,h=frame.queryComponent().getSize()
                if 0<w<=1600 and 0<h<=1000: break
                time.sleep(.05)
            assert 0<w<=1600 and 0<h<=1000,(w,h)
            assert proc.poll() is None
        finally:
            proc.terminate()
            proc.wait(4)
        (root/"profile"/"state").unlink(missing_ok=True)
        proc=subprocess.Popen([sys.argv[1],"--new-window"],env=env)
        try:
            assert find("New File").queryAction().doAction(0)
            editor=find("Editor").queryText()
            assert editor.characterCount==0
            if nested:
                from Xlib.display import Display
                windows=Display().screen().root.query_tree().children
                outer=str(next(w.id for w in windows if w.get_geometry().width==1600))
                subprocess.run(["xdotool","windowfocus",outer,"mousemove","--window",outer,"800","500","click","1"],check=True)
                time.sleep(.35)
                subprocess.run(["xdotool","type","--delay","60","Ferry"],check=True)
                time.sleep(.5)
                assert editor.getText(0,-1)=="Ferry",editor.getText(0,-1)
                print("Wayland keyboard input passed")
        finally:
            proc.terminate()
            proc.wait(4)
        print("Wayland without X, heading and body text, New File and empty editor passed")
    finally:
        display.terminate()
        display.wait(5)
