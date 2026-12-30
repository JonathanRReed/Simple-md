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
    first=tree("first-command")
    key("Down")
    following=tree("next-command")
    ui.type_text("outline")
    time.sleep(.35)
    palette=tree("palette")
    key("Escape")
    back=tree("returned")
    for current,role,name in [(reader,"Document","Markdown document"),(editor,"Edit","Markdown editor"),
                              (back,"Edit","Markdown editor")]:
        assert current["active"] and "Harbor" in current["text"],current
        assert any(n["name"]==name and n["role"]=="ControlType."+role and n["focus"] for n in current["nodes"]),name
    def selection(tree):
        names=[n["name"] for n in tree["nodes"] if n["role"]=="ControlType.ListItem" and n["focus"]]
        assert len(names)==1,names
        return names[0]
    assert selection(first)!=selection(following)
    assert any("Outline" in n["name"] and n["focus"] and n["role"]=="ControlType.ListItem"
               for n in palette["nodes"]),palette


def notifications(win):
    # provider.exe also contains the external UIA client built by the Windows job.
    log=out/"notifications.txt"
    def lines():
        return log.read_text(encoding="utf-8").splitlines()
    with log.open("wb") as output:
        client=sp.Popen(["build/provider.exe","--listen",str(win)],stdin=sp.PIPE,stdout=output)
        try:
            wait(lambda:"ready" in lines(),"UIA registration")
            key("ctrl","shift","j")
            wait(lambda:"2 Press Esc to exit Zen" in lines(),"polite notice")
            key("Escape")
            note.write_bytes(b"# Harbor\n\nNorth pier.")
            def has_mark():
                tree=json.loads(sp.check_output([*ps,"windows/access.ps1",str(win)],timeout=12))
                return any(n["name"]=="Deleted: coast" for n in tree["nodes"])
            wait(has_mark,"updated deletion mark")
            key("Tab")
            wait(lambda:"2 Deleted: coast" in lines(),"removed words")
            key("Escape")
            key("ctrl","alt","3")
            key("ctrl","a")
            ui.type_text("local")
            time.sleep(.5)
            note.write_bytes(b"incoming")
            conflict="0 Draft: local    Disk: incoming    File > Compare Versions"
            wait(lambda:conflict in lines(),"urgent disk conflict")
            time.sleep(.5)
            client.communicate(b"\n",timeout=5)
            assert client.returncode==0
            assert lines().count(conflict)==lines().count("2 Press Esc to exit Zen")==lines().count("2 Deleted: coast")==1,lines()
        finally:
            if client.poll() is None:
                client.kill()
                client.wait(timeout=5)
            print("UIA",lines(),flush=True)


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
    if all(n&0xffff==0x409 for n in layouts):
        print("Only US input is configured. East Asian candidate composition not run.",flush=True)
    key("ctrl","alt","3")
    key("ctrl","Home")
    ui.type_text("ferry")
    key("ctrl","a")
    key("ctrl","c")
    assert ui.clipboard()=="ferry"+raw
    # Ask the OS to compose a dead-key accent. Only change the keyboard
    # layout of the disposable test process, and restore it on exit.
    from ctypes import wintypes
    user.LoadKeyboardLayoutW.restype=wintypes.HANDLE
    user.GetKeyboardLayout.restype=wintypes.HANDLE
    thread=ui.processes.GetWindowThreadProcessId(win)[0]
    previous=user.GetKeyboardLayout(thread)
    intl=user.LoadKeyboardLayoutW("00020409",0x80)
    if not intl or intl==previous:
        print("US International layout unavailable",flush=True)
        return
    try:
        gui.SendMessage(win,getattr(con,"WM_INPUTLANGCHANGEREQUEST",0x50),0,intl)
        if user.GetKeyboardLayout(thread)!=intl:
            print("System declined a US International layout change",flush=True)
            return
        key("ctrl","Home")
        api.keybd_event(0xde,api.MapVirtualKey(0xde,0),0,0)
        api.keybd_event(0xde,api.MapVirtualKey(0xde,0),con.KEYEVENTF_KEYUP,0)
        key("e")
        key("ctrl","a")
        key("ctrl","c")
        assert ui.clipboard()=="éferry"+raw,ui.clipboard()[:10]
        print("System dead-key composition passed",flush=True)
    finally:
        gui.SendMessage(win,getattr(con,"WM_INPUTLANGCHANGEREQUEST",0x50),0,previous)
        user.UnloadKeyboardLayout(ctypes.c_void_p(intl))


errors=[]
for check in (accessibility,input_method,drop,handoff,notifications):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        raw="# Harbor\n\nNorth coast."
        note=root/"Harbor.md"
        note.write_bytes(raw.encode())
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"home"),SIMPLEMD_BLOOD_SCALE="1")
        if check==notifications:
            (root/"home").mkdir()
            (root/"home/config").write_text("autosave = false\n")
            env["SIMPLEMD_BLOOD_EDIT_ONLY"]=str(root)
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
        if check==notifications:
            assert note.read_bytes()==b"incoming"
        else:
            assert note.read_bytes()==raw.encode()
assert not errors,errors
