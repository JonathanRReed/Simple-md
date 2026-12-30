"""Type known letters at difficult moments and compare the note with what was sent.

The app's own thread is stopped from outside while the keys arrive, so each burst
waits in the system's queue exactly as it does behind a slow frame or a cold disk.
Every key is sent once. A late key is measured, a missing or misplaced one fails.
"""
import ctypes
import os
from pathlib import Path
import random
import signal
import subprocess as sp
import sys
import tempfile
import time

assert os.environ.get("GITHUB_ACTIONS")=="true" or os.environ.get("SIMPLEMD_XVFB")=="1"
win=sys.platform=="win32"
sys.path.insert(0,str(Path("windows" if win else "linux").resolve()))
import window_input as ui

exe=Path(sys.argv[1]).resolve()
wanted=sys.argv[2:]
pick=random.Random(20261229)


def row(n):
    return "".join(pick.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(n))


if win:
    kernel=ctypes.windll.kernel32
    kernel.OpenThread.restype=ctypes.c_void_p

    class Frozen:
        """Stop only the thread that owns the window."""
        def __enter__(self):
            thread=ui.processes.GetWindowThreadProcessId(window)[0]
            self.handle=ctypes.c_void_p(kernel.OpenThread(2,False,thread))
            assert self.handle and kernel.SuspendThread(self.handle)==0
        def __exit__(self,*error):
            kernel.ResumeThread(self.handle)
            kernel.CloseHandle(self.handle)

    def send(*items):
        batch=[]
        for item in items:
            for chord in ([(c,) for c in item] if isinstance(item,str) else [item]):
                batch+=ui.strokes(*chord)
        ui.submit(batch)

    def front(target):
        """Bring a window forward without a key that means something to it."""
        ui.submit([ui.Input(1,ui.Payload(key=ui.Keyboard(0xe8,0,up,0,0))) for up in (0,2)])
        ui.gui.SetForegroundWindow(target)

    def windows():
        found=[]
        def visit(w,_):
            if ui.gui.IsWindowVisible(w) and ui.gui.GetClassName(w)=="SimpleMDBlood" and ui.pid(w)==proc.pid:
                found.append(w)
        ui.gui.EnumWindows(visit,None)
        return found
else:
    from Xlib import X, XK
    from Xlib.ext import xtest
    names={"ctrl":"Control_L","alt":"Alt_L","shift":"Shift_L","comma":"comma","space":"space"}

    class Frozen:
        def __enter__(self):
            os.kill(proc.pid,signal.SIGSTOP)
        def __exit__(self,*error):
            os.kill(proc.pid,signal.SIGCONT)

    def send(*items):
        for item in items:
            for chord in ([(c,) for c in item] if isinstance(item,str) else [item]):
                codes=[ui.server.keysym_to_keycode(XK.string_to_keysym(names.get(k,k))) for k in chord]
                assert all(codes),chord
                for code in codes: xtest.fake_input(ui.server,X.KeyPress,code)
                for code in reversed(codes): xtest.fake_input(ui.server,X.KeyRelease,code)
        ui.server.sync()

    front=ui.focus

    def windows():
        ids=ui.tool("search","--onlyvisible","--pid",proc.pid,"--name","SimpleMD Blood").splitlines()
        return [ui.server.create_resource_object("window",int(i)) for i in ids]


def until(read,why,limit=10):
    end=time.monotonic()+limit
    while time.monotonic()<end:
        assert proc.poll() is None,(why,"exit",proc.returncode)
        try:
            value=read()
        except sp.CalledProcessError:
            value=None  # For a moment no window has the keyboard.
        if value:
            return value
        time.sleep(.01)
    raise AssertionError(why)


def settle():
    """Wait until the app has answered everything that was sent before."""
    if win:
        ctypes.windll.user32.SendMessageTimeoutW(window,0,0,0,0,5000,None)
    time.sleep(.25)


def put(value):
    """xclip returns before the text is really on the clipboard."""
    ui.clipboard(value)
    until(lambda:ui.clipboard()==value,"clipboard")


def text(limit=6):
    """The words of the note. The clipboard changes only when the app copies."""
    put("pending")
    send(("ctrl","a"),("ctrl","c"))
    def read():
        value=ui.clipboard()
        return value if value!="pending" else None
    try:
        return until(read,"copy",limit)
    except AssertionError:
        return "(nothing copied)"


def burst(*items,hold=.35):
    """All keys arrive while the app is busy."""
    with Frozen():
        send(*items)
        time.sleep(hold)


def same(expected,why):
    settle()
    got=text()
    if got!=expected:
        at=next((i for i,(a,b) in enumerate(zip(got,expected)) if a!=b),min(len(got),len(expected)))
        raise AssertionError(f"{why}: {len(got)} of {len(expected)} letters, first difference at {at}: "
                             f"{got[max(0,at-8):at+24]!r} instead of {expected[max(0,at-8):at+24]!r}")


CLEAR=("ctrl","a")
def plain():
    for n in (1,63,64,65,200,500):
        r=row(n)
        burst(CLEAR,r)
        same(r,f"{n} keys at once")


def quick():
    r=row(300)
    send(CLEAR)
    for c in r:
        send(c)
        time.sleep(.002)
    same(r,"300 keys, 2 ms apart")


def held():
    """One key held down while the app is busy."""
    r=row(3)
    if win:
        down,up=ui.strokes("k")
        with Frozen():
            send(CLEAR,r)
            ui.submit([down]*40+[up])
            send(r)
            time.sleep(.35)
        same(r+"k"*40+r,"a key held for 40 letters")
        # Windows may put repeats of a waiting key in one message, with their number.
        send(CLEAR,r)
        settle()
        for key,times in ((0x4b,5),(0x08,2),(0x4b,1)):
            scan=ui.api.MapVirtualKey(key,0)<<16
            ui.gui.PostMessage(window,0x100,key,scan|times)
            ui.gui.PostMessage(window,0x101,key,scan|0xc0000001)
            settle()
        same(r+"kkkk","a waiting key with its number of repeats")
    else:
        code=ui.server.keysym_to_keycode(XK.string_to_keysym("k"))
        with Frozen():
            send(CLEAR,r)
            for _ in range(40): xtest.fake_input(ui.server,X.KeyPress,code)
            xtest.fake_input(ui.server,X.KeyRelease,code)
            send(r)
            time.sleep(.35)
        # The system merges presses without a release, so compare the ends.
        settle()
        got=text()
        assert got.startswith(r+"k") and got.endswith("k"+r) and set(got[3:-3])=={"k"},got


def large():
    """Typing without a pause in a note of a megabyte."""
    line="The ferry leaves at noon and returns before the evening tide.\n"
    put(line*17000)
    send(CLEAR,("ctrl","v"))
    settle()
    size=len(text(20))
    assert size>=len(line)*17000,("large note",size)
    send(("ctrl","End"))
    settle()
    r=row(150)
    for c in r:
        send(c)
        time.sleep(.004)
    burst(("Return",),r)
    settle()
    got=text(20)
    assert got.endswith("\n"+r+"\n"+r),("large note",got[-320:],r)


def replace():
    # The first new letter is the one that was selected.
    send(CLEAR,"a")
    settle()
    burst(CLEAR,"apple")
    same("apple","typing over the same letter")
    a,b=row(9),row(9)
    burst(CLEAR,a,CLEAR,b)
    same(b,"typing, Select All, typing")


def paste():
    a,b=row(8),row(8)
    send(CLEAR,"x")
    settle()
    put("PASTED")
    burst(CLEAR,a,("ctrl","v"),b)
    same(a+"PASTED"+b,"paste between letters")
    # Terminal programs offer plain text only, whatever kind is asked for.
    lines="One line.\nTwo lines.\n"
    put(lines)
    burst(CLEAR,a,("ctrl","v"),b)
    same(a+lines+b,"paste two lines between letters")


def slow_paste():
    """The program that copied the text answers late, while someone types on."""
    if win: return
    a,b=row(6),row(6)
    for keys,want in (((a,),"PASTED"+a),((a,CLEAR,b),b)):
        send(CLEAR,"x")
        settle()
        put("PASTED")
        here=("DISPLAY="+os.environ["DISPLAY"]).encode()
        owner=max(int(pid) for pid in sp.run(["pgrep","xclip"],capture_output=True,text=True).stdout.split()
                  if here in Path("/proc",pid,"environ").read_bytes().split(b"\0"))
        os.kill(owner,signal.SIGSTOP)
        send(CLEAR,("ctrl","v"))
        time.sleep(.2)
        send(*keys)
        time.sleep(.3)
        os.kill(owner,signal.SIGCONT)
        same(want,"typing during a slow paste")


def undo():
    send(CLEAR,"x")
    settle()
    a=row(6)
    burst(CLEAR,a,("Return",),a,("BackSpace",) if not win else ("back",),a)
    same(a+"\n"+a[:-1]+a,"Return and Backspace between letters")


def find():
    a,b=row(6),row(6)
    send(CLEAR,"x")
    settle()
    burst(CLEAR,a,("ctrl","f"),"qqq",("Escape",),b)
    same(a+b,"opening and closing Find")


def commands():
    a,b=row(6),row(6)
    burst(CLEAR,a,("ctrl","shift","p"),"qqq",("Escape",),b)
    same(a+b,"opening and closing the command list")


def settings():
    a,b=row(6),row(6)
    burst(CLEAR,a,("ctrl","comma"),("Escape",),b)
    same(a+b,"opening and closing Settings")


def views():
    a,b,c,d=(row(5) for _ in range(4))
    burst(CLEAR,a,("ctrl","alt","1"),b,("ctrl","alt","2"),c,("ctrl","alt","3"),d)
    same(a+b+c+d,"changing the view")


def tabs():
    a,b,c=row(6),row(6),row(6)
    send(CLEAR,"x")
    settle()
    burst(CLEAR,a,("ctrl","t"),b,hold=.35)
    same(b,"a new tab")
    burst(CLEAR,c,("ctrl","Tab"),b,("ctrl","Tab"),"zz")
    same(c+"zz","going to the next tab and back")
    send(("ctrl","Tab"))
    settle()
    same(a+b,"the other tab")
    send(("ctrl","Tab"))
    settle()
    send(CLEAR,("Delete",),("ctrl","w"))
    settle()


def question():
    """Letters at every moment after the question goes away."""
    late=[]
    send(("ctrl","t"))
    settle()
    a=row(5)
    send(a)
    settle()
    kept=a
    for wait in [0,0,0,0,.005,.01,.02,.03,.05,.07,.1,.13,.16,.2,.3,.4]*rounds:
        send(("ctrl","w"))
        until(lambda:ui.dialog(window) is not None,"question")
        time.sleep(.12)
        send(("Escape",))
        start=time.monotonic()
        until(lambda:ui.active(window),"question gone")
        gone=time.monotonic()
        if wait: time.sleep(wait)
        b=row(7)
        send(b)
        kept+=b
        if win:
            ctypes.windll.user32.SendMessageTimeoutW(window,0,0,0,0,5000,None)
            late.append(round((time.monotonic()-gone-wait)*1000))
        settle()
        got=text()
        send(("ctrl","End"))
        settle()
        assert got==kept,(f"letters {round(wait*1000)} ms after the question",got[-20:],kept[-20:],late)
    if late: print("The app answered this many ms after the question:",late,flush=True)
    # X11 gives a key to the window that has the focus as it is pressed. Windows decides
    # when the program asks for it, so letters behind a slow Escape belong to the note.
    if win:
        for hold in (.1,.4,.9)*rounds:
            send(("ctrl","w"))
            until(lambda:ui.dialog(window) is not None,"question")
            time.sleep(.2)
            b=row(7)
            burst(("Escape",),b,hold=hold)
            until(lambda:ui.active(window),"question gone")
            kept+=b
            settle()
            got=text()
            send(("ctrl","End"))
            settle()
            assert got==kept,(f"letters sent with Escape, {hold} s busy",got[-20:],kept[-20:])
    send(CLEAR,("Delete",),("ctrl","w"))
    settle()


def late():
    """A busy app gives the picture of the failed run: no copy at 0.38 s, then the copy."""
    r=row(20)
    send(CLEAR,r)
    settle()
    put("pending")
    with Frozen():
        send(("ctrl","a"))
        time.sleep(.19)
        send(("ctrl","c"))
        time.sleep(.19)
        assert ui.clipboard()=="pending"
    start=time.monotonic()
    until(lambda:ui.clipboard()==r,"late copy")
    print("Copy arrived",round((time.monotonic()-start)*1000),"ms after the app went on",flush=True)


def file_windows():
    """Open and Go to Line: letters before they come and as soon as they are gone."""
    kept=""
    send(CLEAR,("Delete",))
    settle()
    for chord in (("ctrl","o"),("ctrl","g"))*2:
        a,b=row(6),row(6)
        burst(a,chord)
        time.sleep(1)
        assert ui.dialog(window) is not None,(chord,"no window")
        send(("Escape",))
        until(lambda:ui.active(window),"note in front")
        send(b)
        kept+=a+b
        settle()
        got=text()
        send(("ctrl","End"))
        settle()
        assert got==kept,(chord,got[-20:],kept[-20:])


def launch():
    """Keys in the first moment the window can take them."""
    r=row(12)
    send(("ctrl","alt",view),CLEAR,r)
    time.sleep(1)
    same(r,"typing as the app opens")


def other_window():
    """Two windows of one process, typing in each."""
    global window
    first=window
    sp.run([exe,"--new-window"],env=env,timeout=20)
    second=until(lambda:next((w for w in windows() if ident(w)!=ident(first)),None),"second window")
    try:
        for target,name in ((second,"second"),(first,"first")):
            window=target
            front(window)
            until(lambda:ui.active(window),name+" window in front")
            if name=="second": send(("ctrl","t"),("ctrl","alt",view))
            settle()
            for test in (plain,replace,paste,find,commands,settings,views):
                try:
                    test()
                except AssertionError as error:
                    raise AssertionError(f"{name} window: {error}")
    finally:
        window=second
        front(window)
        settle()
        send(CLEAR,("Delete",),("ctrl","w"))
        settle()
        window=first
        front(window)
        settle()


def ident(w):
    return w if win else w.id


def another_program():
    """Leave for another program and type at once after coming back."""
    if win:
        other=sp.Popen([sys.executable,"-c","import ctypes,sys;ctypes.windll.user32.MessageBoxW(0,'Other','Other program',0)"])
        there=until(lambda:ui.gui.FindWindow(None,"Other program"),"other program")
    else:
        other=sp.Popen(["/usr/bin/python3","-c","import gi;gi.require_version('Gtk','3.0');from gi.repository import Gtk;"
                        "Gtk.Window(title='Other program').show_all();Gtk.main()"])
        there=until(lambda:next((ui.server.create_resource_object("window",int(i)) for i in
            sp.run(["xdotool","search","--onlyvisible","--name","Other program"],capture_output=True,text=True).stdout.split()),None),"other program")
    try:
        time.sleep(.3)
        front(window)
        until(lambda:ui.active(window),"window in front")
        send(CLEAR,"x")
        settle()
        kept="x"
        for wait in (0,.02,.1)*2:
            front(there)
            until(lambda:not ui.active(window),"other program in front")
            time.sleep(.15)
            front(window)
            until(lambda:ui.active(window),"back in front")
            time.sleep(wait)
            b=row(8)
            send(b)
            kept+=b
            settle()
            got=text()
            send(("ctrl","End"))
            settle()
            assert got==kept,(f"{wait} s after coming back",got[-20:],kept[-20:])
    finally:
        other.kill()
        other.wait()
        front(window)
        settle()


checks=[late,plain,quick,held,large,replace,paste,slow_paste,undo,find,commands,settings,views,tabs,question,file_windows,launch,another_program,other_window]
view=os.environ.get("VIEW","3")
rounds=int(os.environ.get("ROUNDS","1"))
failures=[]
for check in checks:
    if wanted and check.__name__ not in wanted:
        continue
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        config=root/"config"
        config.write_text("appearance = light\ntab-style = top\nautosave = false\nui-motion = off\nspellcheck = false\n")
        note=root/"Ferry.md"
        note.write_text("start")
        env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=tmp,SIMPLEMD_BLOOD_SCALE="1",LANG="C.UTF-8")
        if not win: env.pop("DBUS_SESSION_BUS_ADDRESS",None) if check is not other_window else None
        proc=sp.Popen([exe,note],cwd=root,env=env)
        began=time.monotonic()
        try:
            window=until(lambda:ui.find(proc.pid),"launch",20)
            front(window)
            until(lambda:ui.active(window),"window in front")
            if check is not launch:
                until(lambda:"ferry" in ui.title(window).lower(),"title")
                ui.resize(window,860,640)
                settle()
                send(("ctrl","alt",view))
                settle()
            check()
            assert note.read_text()=="start"
            print(check.__name__,"passed",round(time.monotonic()-began,1),"s",flush=True)
        except Exception as error:
            print(check.__name__,"FAILED:",error,flush=True)
            failures.append(check.__name__)
        finally:
            if proc.poll() is None:
                if not win: os.kill(proc.pid,signal.SIGCONT)
                proc.kill()
                proc.wait(timeout=5)
        if win: time.sleep(.3)
assert not failures,failures
