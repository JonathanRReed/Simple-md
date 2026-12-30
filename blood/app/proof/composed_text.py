"""Accents and Japanese go to the field with the keyboard: the note, Find, the command list or Settings.

Run in Xvfb with a window manager: composed_text.py EXE [accents|ibus], or both without a choice. Keys wait while the app is stopped,
so every accent sits between ordinary letters in one queue.
"""
import os
from pathlib import Path
import signal
import subprocess as sp
import sys
import tempfile
import time

assert os.environ.get("SIMPLEMD_XVFB")=="1"
if len(sys.argv)==2:
    sys.exit(max(sp.run([sys.executable,"-Bu",__file__,sys.argv[1],part]).returncode for part in ("accents","ibus")))
exe,ibus=Path(sys.argv[1]).resolve(),sys.argv[2]=="ibus"
stop=os.environ.get("SIMPLEMD_FREEZE","1")=="1"


def call(*args,**more):
    return sp.run([str(a) for a in args],check=True,capture_output=True,text=True,timeout=20,**more).stdout


def keys(*names,pause=0):
    call("xdotool","key","--delay",pause,*names)


def copied():
    sp.run(["xclip","-selection","clipboard","-in"],input=b"pending",check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
    while call("xclip","-selection","clipboard","-o")!="pending": time.sleep(.02)
    keys("ctrl+a","ctrl+c")
    for _ in range(30):
        time.sleep(.1)
        value=call("xclip","-selection","clipboard","-o")
        if value!="pending": return value
    return "(nothing copied)"


def burst(*names):
    """Accents need no answer from another program, so they can all wait."""
    if ibus: return keys(*names,pause=130)
    if stop: os.kill(app.pid,signal.SIGSTOP)
    keys(*names)
    time.sleep(.2)
    if stop: os.kill(app.pid,signal.SIGCONT)


ACCENT=["dead_acute","e"]
WORD=[*"nihon","space","Return"]
failures=[]
def same(got,want,why):
    print(why,repr(got),flush=True)
    if got!=want: failures.append((why,got,want))


with tempfile.TemporaryDirectory() as folder:
    root=Path(folder)
    note=root/"Test.md"
    note.write_text("Harbor")
    (root/"profile").mkdir()
    (root/"profile/config").write_text("autosave = false\n")
    runner=os.environ.get("SIMPLEMD_RUNNER","").split()
    def path(p): return "Z:"+str(p).replace("/","\\") if runner else str(p)
    env=dict(os.environ,HOME=folder,SIMPLEMD_BLOOD_HOME=path(root/"profile"),LANG="C.UTF-8",XDG_RUNTIME_DIR=folder)
    if ibus:
        call("setxkbmap","us")
        env.update(GTK_IM_MODULE="ibus",XMODIFIERS="@im=ibus")
        os.environ.update(env)
        daemon=sp.Popen(["ibus-daemon","--xim","--panel","disable"])
        time.sleep(2)
    else:
        env.update(GTK_IM_MODULE="gtk-im-context-simple")
        call("setxkbmap","-layout","us","-variant","intl")
    app=sp.Popen([*runner,exe,path(note)],env=env)
    try:
        for _ in range(100):
            found=sp.run(["xdotool","search","--onlyvisible","--name","SimpleMD Blood"],capture_output=True,text=True).stdout.split()
            if found: break
            time.sleep(.1)
        call("xdotool","windowactivate","--sync",found[0])
        for _ in range(10):
            time.sleep(.6)
            keys("ctrl+alt+3")
            time.sleep(.3)
            if copied()=="Harbor": break
        else: raise AssertionError("the note did not open")
        if ibus:
            sp.run(["ibus","engine","mozc-jp"],timeout=12)
            time.sleep(.7)
            assert call("ibus","engine").strip()=="mozc-jp"
            keys("Hiragana_Katakana",pause=130)
            typed,shown=WORD,"日本"
        else:
            typed,shown=ACCENT,"é"
        burst("ctrl+a",*typed,*typed,*(["x"] if not ibus else []))
        kept=shown*2+("x" if not ibus else "")
        time.sleep(.4)
        same(copied(),kept,"note")
        for name,chord in (("Find","ctrl+f"),("command list","ctrl+shift+p"),("Settings","ctrl+comma")):
            keys("ctrl+End")
            time.sleep(.3)
            if stop and not ibus: burst(chord,*typed)
            else:
                keys(chord)
                time.sleep(.5)
                burst(*typed)
            time.sleep(.5)
            if name!="Settings": same(copied(),shown,name+" field")
            keys("Escape")
            time.sleep(.4)
            same(copied(),kept,"note after "+name)
            if failures and failures[-1][0]=="note after "+name: kept=failures[-1][1]
        assert note.read_text()=="Harbor"
    finally:
        app.kill()
        app.wait(5)
        if ibus:
            daemon.terminate()
            daemon.wait(5)
assert not failures,failures
print("Composed text passed")
