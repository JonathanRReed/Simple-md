"""A second process uses AT-SPI on its own bus and virtual display."""
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import pyatspi as at
from gi.repository import GLib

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
def pump(seconds):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        if not GLib.MainContext.default().iteration(False): time.sleep(.005)

def names(parent):
    return [n.name for n in parent]
def has_focus(obj):
    return obj.getState().contains(at.STATE_FOCUSED)
def menus(editor, wid, note):
    events=[]
    def changed(event):
        if event.detail1 and event.source.get_process_id()==p.pid:
            events.append(event.source.name)
    def expect(obj):
        pump(.25)
        assert has_focus(obj) and events and events[-1]==obj.name,(obj.name,events,has_focus(obj))
        events.clear()
    def press(obj):
        assert obj.queryAction().doAction(0),obj.name
        pump(.25)
    at.Registry.registerEventListener(changed,"object:state-changed:focused")
    try:
        call("xdotool","mousemove","--window",wid,"100","16","click","1")
        pump(.3)
        bar=target("Menu bar")
        assert bar.getRole()==at.ROLE_MENU_BAR
        assert names(bar)==["SimpleMD","File","Recent","Edit","Format","Table","View","Go","Window","Help"],names(bar)
        file=bar[1]
        assert file.getRole()==at.ROLE_MENU and "New Tab" in names(file),names(file)
        key("Escape")
        expect(editor)
        assert not names(file)
        key("F10","Right","Right","Right","Right","Right")
        table=bar[5]
        expect(table)
        book=(Path(__file__).resolve().parents[1]/"app/menus.blood").read_text()
        book=book.split('book.menu("Table"',1)[1].split('book.menu("View"',1)[0]
        labels=re.findall(r'book\.item\([^,]+, "([^"]+)"',book)
        assert labels and names(table)==labels,names(table)
        key("Down")
        expect(table[0])
        assert not has_focus(editor) and table[0].getState().contains(at.STATE_ENABLED)
        key("Down")
        expect(table[1])
        assert not table[1].getState().contains(at.STATE_ENABLED)
        table[1].queryAction().doAction(0)
        pump(.2)
        assert names(table)==labels and has_focus(table[1])
        key("Up")
        expect(table[0])
        key("Escape")
        expect(editor)
        assert not names(table)
        view=bar[6]
        press(view)
        system=view[names(view).index("Match System")]
        assert system.getRole()==at.ROLE_CHECK_MENU_ITEM and system.getState().contains(at.STATE_CHECKED)
        dark=view[names(view).index("Dark")]
        assert dark.getRole()==at.ROLE_CHECK_MENU_ITEM and not dark.getState().contains(at.STATE_CHECKED)
        key("Up")
        expect(dark)
        key("Escape")
        press(bar[4])
        bold=bar[4][0]
        assert bold.name=="Bold" and bold.queryAction().getKeyBinding(0)==";;Ctrl+B"
        key("Down")
        expect(bold)
        key("Return")
        expect(editor)
        assert "****" in editor.queryText().getText(0,-1)
        key("ctrl+z")
        call("xdotool","mousemove","--window",wid,"350","250","click","3")
        pump(.4)
        popup=target("Context menu")
        assert names(popup)[:3]==["Cut","Copy","Paste"],names(popup)
        key("Down")
        expect(popup[0])
        key("Escape")
        expect(editor)
        press(file)
        assert "Reload" in names(file)
        key("Down")
        expect(file[0])
        before=editor.queryText().getText(0,-1)
        note.unlink()
        for _ in range(50):
            pump(.1)
            if not names(file): break
        assert not names(file),names(file)
        key("Return")
        expect(editor)
        assert editor.queryText().getText(0,-1)==before
        press(file)
        assert "Recreate Missing File" in names(file) and "Reload" not in names(file),names(file)
        press(file[names(file).index("New Window")])
        pump(.5)
        bars=[n for n in objects(at.Registry.getDesktop(0)) if n.getRole()==at.ROLE_MENU_BAR]
        assert len(bars)==2,bars
        other=next(n for n in bars if n!=bar)
        windows=call("xdotool","search","--onlyvisible","--name","SimpleMD Blood").splitlines()
        call("xdotool","windowfocus",next(w for w in windows if w!=wid))
        press(other[1])
        expect(other[1])
        assert names(other[1]) and not names(file)
        key("Escape")
        pump(.2)
        assert not names(other[1])
        key("ctrl+w")
        call("xdotool","windowfocus",wid)
        pump(.4)
        assert p.poll() is None
        assert [n for n in objects(at.Registry.getDesktop(0)) if n.getRole()==at.ROLE_MENU_BAR]==[bar]
        print("AT-SPI menu bar, rows, focus events, commands, context menu, changing rows and two windows passed")
    finally:
        at.Registry.deregisterEventListener(changed,"object:state-changed:focused")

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
        key("Escape")  # Dismiss the outline and return to the editor.
        menus(editor,wid,note)
        print("AT-SPI heading, text, Unicode range, bounds, selection, caret and picker focus passed")
    finally:
        p.terminate()
        p.wait(5)

# Orca subscribes to this event. AT-SPI puts the live priority in detail1.
from gi.repository import Atspi
events=[]
def received(event):
    if event.source.get_process_id()==p.pid:
        events.append((event.detail1,event.any_data))
        print("AT-SPI",*events[-1],flush=True)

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
