"""External UI Automation, native drop, input sources and desktop activation."""
import ctypes
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time
import traceback
import win32api as api
import win32con as con
import win32gui as gui
import window_input as ui

assert sys.platform=="win32" and os.getenv("GITHUB_ACTIONS")=="true"
exe=Path(sys.argv[1]).resolve()
out=Path("build/windows-desktop/access")
out.mkdir(parents=True,exist_ok=True)
ps=["powershell.exe","-NoProfile","-NonInteractive","-STA","-File"]


def wait(read,why):
    end=time.monotonic()+10
    while time.monotonic()<end:
        result=read()
        if result:
            return result
        time.sleep(.06)
    raise AssertionError(why)


def key(*names):
    ui.key(*names)
    time.sleep(.3)


def opened():
    win=wait(lambda:ui.find(proc.pid),"reader window")
    ui.focus(win)
    wait(lambda:ui.active(win) and "harbor" in ui.title(win).lower(),"focused note")
    ui.resize(win,820,580)
    time.sleep(.4)
    return win


def accessibility(win):
    def tree(label):
        data=json.loads(sp.check_output([*ps,"windows/access.ps1",str(win)],timeout=12))
        (out/(label+".json")).write_text(json.dumps(data,indent=2))
        print(label,data["nodes"][:3],"active",data["active"],flush=True)
        return data
    reader=tree("reader")
    key("ctrl","alt","3")
    editor=tree("editor")
    key("ctrl","shift","p")
    ui.type_text("outline")
    time.sleep(.35)
    palette=tree("palette")
    key("Escape")
    back=tree("returned")
    for current,role,name in [(reader,"Document","Markdown document"),(editor,"Edit","Markdown editor"),
                              (back,"Edit","Markdown editor")]:
        assert current["active"] and "Harbor" in current["text"],current
        assert any(n["name"]==name and n["role"]=="ControlType."+role and n["focus"] for n in current["nodes"]),name
    assert any("Outline" in n["name"] and n["focus"] and n["role"]=="ControlType.ListItem"
               for n in palette["nodes"]),palette


def drop(win):
    note=root/"Landing.md"
    note.write_text("# Landing")
    source=sp.Popen([*ps,"windows/drop.ps1",note])
    try:
        panel=wait(lambda:gui.FindWindow(None,"Drop a local note"),"drag source")
        time.sleep(.4)
        api.SetCursorPos(gui.ClientToScreen(panel,(60,35)))
        api.mouse_event(con.MOUSEEVENTF_LEFTDOWN,0,0,0,0)
        try:
            for x in range(100,521,20):
                api.SetCursorPos((x,180))
                time.sleep(.045)
        finally:
            api.mouse_event(con.MOUSEEVENTF_LEFTUP,0,0,0,0)
        assert source.wait(timeout=5)==0
        wait(lambda:"landing" in ui.title(win).lower(),"drop not received")
        ui.focus(win)
        time.sleep(.3)
        ui.shot(win).save(out/"drop.png")
    finally:
        if source.poll() is None:
            source.kill()
            source.wait(timeout=5)


def handoff(win):
    other=sp.Popen([exe,"--new-window"],env=env)
    try:
        assert other.wait(timeout=6)==0
        def count():
            ids=[]
            gui.EnumWindows(lambda w,_: ids.append(w) if gui.IsWindowVisible(w)
                            and gui.GetClassName(w)=="SimpleMDBlood" and ui.pid(w)==proc.pid else None,None)
            return len(ids)==2
        wait(count,"new window did not belong to original reader")
    finally:
        if other.poll() is None:
            other.kill()
            other.wait(timeout=5)


def input_method(win):
    user=ctypes.windll.user32
    count=user.GetKeyboardLayoutList(0,None)
    layouts=(ctypes.c_void_p*count)()
    user.GetKeyboardLayoutList(count,layouts)
    print("Keyboard layout identifiers",[hex(n&0xffff) for n in layouts],flush=True)
    if not any(ctypes.windll.imm32.ImmIsIME(ctypes.c_void_p(n)) for n in layouts):
        print("Not run: Windows image has no installed IME for composition",flush=True)
    key("ctrl","alt","3")
    key("ctrl","Home")
    ui.type_text("ferry")
    key("ctrl","a")
    key("ctrl","c")
    assert ui.clipboard()=="ferry"+raw


errors=[]
for check in (accessibility,input_method,drop,handoff):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        raw="# Harbor\n\nNorth coast."
        note=root/"Harbor.md"
        note.write_bytes(raw.encode())
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"home"),SIMPLEMD_BLOOD_SCALE="1")
        proc=sp.Popen([exe,note],env=env,cwd=root)
        try:
            check(opened())
            print(check.__name__,"passed",flush=True)
        except Exception:
            traceback.print_exc()
            errors.append(check.__name__)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=6)
        assert note.read_bytes()==raw.encode()
assert not errors,errors
