"""Print generated content through GTK's file-only backend in a private session."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import pyatspi as at

assert os.environ["SIMPLEMD_XVFB"]=="1" and os.environ["DBUS_SESSION_BUS_ADDRESS"]

def walk(parent):
    for child in parent:
        yield child
        yield from walk(child)

def call(*args):
    return subprocess.check_output(args,timeout=5)

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    (root/"gtk-3.0").mkdir()
    (root/"gtk-3.0/settings.ini").write_text("[Settings]\ngtk-print-backends=file\n")
    (root/"Documents").mkdir()
    note=root/"Harbor.md"
    note.write_text("# Harbor\n\nThe ferry leaves at noon.\n")
    env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(root/"profile"),XDG_CONFIG_HOME=tmp,
             XDG_CACHE_HOME=tmp,GTK_PRINT_BACKENDS="file",LANG="C.UTF-8")
    p=subprocess.Popen([sys.argv[1],note],env=env,cwd=tmp)
    try:
        wid=call("xdotool","search","--onlyvisible","--sync","--name","SimpleMD Blood").splitlines()[0]
        call("xdotool","windowfocus",wid)
        time.sleep(.5)
        call("xdotool","key","ctrl+p")
        time.sleep(1)
        nodes=list(walk(at.Registry.getDesktop(0)))
        cell=next(n for n in nodes if n.name=="Print to File" and n.getRoleName()=="table cell")
        x,y,w,h=cell.queryComponent().getExtents(at.DESKTOP_COORDS)
        call("xdotool","mousemove",str(x+w//2),str(y+h//2),"click","1")
        time.sleep(.55)
        nodes=list(walk(at.Registry.getDesktop(0)))
        assert cell.getState().contains(at.STATE_SELECTED)
        assert [n.name for n in nodes if n.getRoleName()=="table cell" and n.name]==["Print to File"]
        assert any(n.name=="~/output.pdf" and n.getRoleName()=="push button" for n in nodes)
        button=next(n for n in nodes if n.name=="Print" and n.getRoleName()=="push button")
        assert button.queryAction().doAction(0)
        output=root/"output.pdf"
        for _ in range(50):
            if output.exists() and b"%%EOF" in output.read_bytes()[-60:]:
                break
            time.sleep(.1)
        assert output.is_file() and p.poll() is None
        text=call("pdftotext","-raw",output,"-")
        assert b"Harbor" in text and b"The ferry leaves at noon." in text,text
        assert note.read_text()=="# Harbor\n\nThe ferry leaves at noon.\n"
        print("The GTK Print dialog produced a PDF with the original words.")
    finally:
        p.terminate()
        p.wait(5)
