"""Drag a real GTK file URI into the running window. Change XSettings in place."""
import os
import signal
import subprocess
import sys
import time
import tempfile
from pathlib import Path
import gi
gi.require_version("Gtk","3.0")
gi.require_version("Gdk","3.0")
from gi.repository import Gdk, Gtk, GLib
from Xlib import display

assert os.environ["SIMPLEMD_XVFB"]=="1"

def call(*args):
    return subprocess.check_output(args,timeout=5)
def spin(seconds=.4):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        GLib.MainContext.default().iteration(False)
        time.sleep(.005)
def drag(file):
    global target
    target=file
    call("xdotool","mousemove","1950","130","mousedown","1")
    spin(.15)
    for x in [1930,1870,1800,1300,700,500,350]:
        call("xdotool","mousemove",str(x),"160")
        spin(.09)
    call("xdotool","mouseup","1")
    spin(.7)
def transfer(widget,ctx,data,info,timestamp):
    data.set_uris([target.as_uri()])

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    note=root/"Sea.md"
    note.write_text("# Sea")
    next_note=root/"Ferry stop.md"
    next_note.write_text("# Harbor")
    image=root/"Boat.png"
    image.write_bytes(Path("spikes/page/moon.png").read_bytes())
    config=root/"settings"
    config.write_text("Gdk/WindowScalingFactor 1\n")
    settings=subprocess.Popen(["xsettingsd","-c",config])
    spin()
    env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(root/"profile"))
    proc=subprocess.Popen([sys.argv[1],note],env=env)
    try:
        wid=call("xdotool","search","--onlyvisible","--sync","--name","SimpleMD Blood").splitlines()[0]
        win=display.Display().create_resource_object("window",int(wid))
        sender=Gtk.Window()
        sender.set_default_size(150,100)
        sender.move(1900,100)
        sender.drag_source_set(Gdk.ModifierType.BUTTON1_MASK,[],Gdk.DragAction.COPY)
        sender.drag_source_add_uri_targets()
        sender.connect("drag-data-get",transfer)
        sender.show_all()
        spin()
        drag(next_note)
        assert b"Harbor" in call("xdotool","getwindowname",wid)
        call("xdotool","windowfocus",wid,"key","ctrl+alt+3")
        spin()
        drag(image)
        call("xdotool","windowfocus",wid,"key","--delay","80","ctrl+a","ctrl+c")
        spin()
        text=call("xclip","-selection","clipboard","-o")
        assert b"![](Boat.png)" in text and text.replace(b"![](Boat.png)",b"")==b"# Harbor",text
        print("Markdown drop, image insertion and selection passed",flush=True)
        for factor in (2,1):
            config.write_text(f"Gdk/WindowScalingFactor {factor}\n")
            settings.send_signal(signal.SIGHUP)
            spin(.7)
            geometry=win.get_geometry()
            print("scale",factor,geometry.width,geometry.height,flush=True)
            assert (geometry.width,geometry.height)==(860*factor,700*factor)
            call("xdotool","key","--delay","65","ctrl+a","ctrl+c")
            spin()
            assert call("xclip","-selection","clipboard","-o")==text
        call("xdotool","key","ctrl+s")
        spin(.5)
        assert "![](Boat.png)" in next_note.read_text() and note.read_text()=="# Sea"
    finally:
        proc.terminate()
        settings.terminate()
        proc.wait(5)
        settings.wait(4)
