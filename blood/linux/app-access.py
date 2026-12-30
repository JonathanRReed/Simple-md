"""A second process uses AT-SPI on its own bus and virtual display."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import pyatspi as at

assert os.environ["SIMPLEMD_XVFB"] == "1" and os.environ["DBUS_SESSION_BUS_ADDRESS"]
def call(*args):
    return subprocess.check_output(args,timeout=6)
def key(*args):
    call("xdotool","key","--delay","60",*args)
    time.sleep(.35)
def objects(parent):
    for node in parent:
        if node:
            yield node
            yield from objects(node)
def target(name):
    for i in range(20):
        for node in objects(at.Registry.getDesktop(0)):
            if node.name==name:
                return node
        time.sleep(.1)
    raise AssertionError([(n.getRoleName(),n.name) for n in objects(at.Registry.getDesktop(0))][:30])
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    note=root/"Harbor.md"
    raw="# Harbor\n\nA 🐈 on the pier.\n"
    note.write_text(raw)
    env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(root/"profile"),LANG="C.UTF-8")
    p=subprocess.Popen([sys.argv[1],note],env=env)
    try:
        wid=call("xdotool","search","--onlyvisible","--sync","--name","SimpleMD Blood").splitlines()[0]
        call("xdotool","windowfocus",wid)
        time.sleep(.45)
        assert target("Harbor").getRoleName()=="heading"
        assert "Harbor" in target("Markdown").queryText().getText(0,-1)
        key("ctrl+alt+3")
        editor=target("Editor")
        text=editor.queryText()
        assert text.getText(0,-1)==raw
        assert text.characterCount==len(raw)
        a=raw.index("🐈")
        assert text.getText(a,a+4)=="🐈 on"
        assert text.setSelection(0,a,a+4)
        time.sleep(.25)
        assert text.getSelection(0)==(a,a+4), text.getSelection(0)
        assert text.getNSelections()==1
        key("ctrl+c")
        assert call("xclip","-selection","clipboard","-o").decode()=="🐈 on"
        r=text.getCharacterExtents(a+2,at.DESKTOP_COORDS)
        assert r[2]>0 and r[3]>0,r
        assert text.setCaretOffset(a+2)
        time.sleep(.2)
        assert text.caretOffset==a+2
        assert text.getNSelections()==0
        key("ctrl+shift+p")
        call("xdotool","type","Outline")
        time.sleep(.3)
        focused=[n.name for n in objects(at.Registry.getDesktop(0)) if n.getState().contains(at.STATE_FOCUSED)]
        print("Focus",focused,flush=True)
        assert any("Outline" in item for item in focused)
        entry=next(n for n in objects(at.Registry.getDesktop(0)) if n.getRoleName()=="list item" and "Outline" in n.name)
        assert entry.queryAction().doAction(0)
        time.sleep(.4)
        assert text.getText(0,-1)==raw
        assert not any("Outline" in n.name and n.getRoleName()=="list item" for n in objects(at.Registry.getDesktop(0)))
        print("AT-SPI heading, text, Unicode range, bounds, selection, caret and picker focus passed")
    finally:
        p.terminate()
        p.wait(5)

# Orca subscribes to this event. AT-SPI puts the live priority in detail1.
from gi.repository import GLib, Atspi
events=[]
def received(event):
    if event.source.get_process_id()==p.pid:
        events.append((event.detail1,event.any_data))
        print("AT-SPI",*events[-1],flush=True)
def pump(seconds):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        GLib.MainContext.default().iteration(False)
        time.sleep(.005)

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    note=root/"Changes.md"
    note.write_text("Alpha beta gamma.\n")
    profile=root/"profile"
    profile.mkdir()
    (profile/"config").write_text("autosave = false\n")
    env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=tmp,LANG="C.UTF-8")
    p=subprocess.Popen([sys.argv[1],note],env=env)
    try:
        wid=call("xdotool","search","--onlyvisible","--sync","--name","SimpleMD Blood").splitlines()[0]
        call("xdotool","windowfocus",wid)
        target("Markdown")
        at.Registry.registerEventListener(received,"object:announcement")
        pump(.5)
        key("ctrl+shift+j")
        key("Escape")
        note.write_text("Alpha gamma.\n")
        assert target("Deleted: beta").getRole()==at.ROLE_PUSH_BUTTON
        key("Tab")
        pump(.5)
        key("Escape")
        key("ctrl+alt+3")
        key("ctrl+a")
        call("xdotool","type","local")
        pump(.6)
        note.write_text("incoming")
        pump(2)
        polite,urgent=Atspi.Live.POLITE,Atspi.Live.ASSERTIVE
        assert events.count((polite,"Press Esc to exit Zen"))==1,events
        assert events.count((polite,"Deleted: beta"))==1,events
        assert events.count((urgent,"Draft: local    Disk: incoming    File > Compare Versions"))==1,events
    finally:
        at.Registry.deregisterEventListener(received,"object:announcement")
        p.terminate()
        p.wait(5)
