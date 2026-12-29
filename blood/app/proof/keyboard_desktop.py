"""Use only OS keystrokes to operate the desktop fields in a disposable profile."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time
import traceback

assert os.environ.get("GITHUB_ACTIONS")=="true"
win=sys.platform=="win32"
port="windows" if win else "linux"
sys.path.insert(0,str(Path(port).resolve()))
import window_input as ui

exe=Path(sys.argv[1]).resolve()
out=Path("build")/(port+"-desktop")/"keyboard"
out.mkdir(parents=True,exist_ok=True)
failures=[]


def until(condition, check, timeout=5):
    start=time.monotonic()
    while time.monotonic()-start<timeout:
        assert proc.poll() is None, (check,"exit",proc.returncode)
        answer=condition()
        if answer:
            return answer
        time.sleep(.05)
    raise AssertionError(check)


def press(*keys):
    until(lambda:ui.active(window),"keyboard focus")
    ui.key(*keys)
    time.sleep(.18)


def copy(expected):
    ui.clipboard("pending")
    press("ctrl","a")
    press("ctrl","c")
    text=until(lambda: (v if (v:=ui.clipboard())!="pending" else None),"clipboard update")
    assert text==expected,(text[:50],expected)


def verify_keys():
    press("ctrl","alt","3")
    copy(raw)
    press("ctrl","End")
    ui.type_text("x")
    copy(raw+"x")
    press("ctrl","z")
    copy(raw)
    press("ctrl","f")
    ui.type_text("coast")
    copy("coast")
    press("Tab")
    ui.type_text("landing")
    copy("landing")
    press("Escape")
    copy(raw)
    press("ctrl","alt","1")
    copy(raw)
    press("ctrl","alt","2")
    copy(raw)
    press("ctrl","alt","0")
    press("ctrl","shift","o")
    ui.type_text("south")
    time.sleep(.35)
    press("Return")
    until(lambda:"south" in ui.title(window).lower(),"Open Quickly")
    press("ctrl","Tab")
    until(lambda:"north" in ui.title(window).lower(),"Switch tab")
    press("ctrl","w")
    until(lambda:"south" in ui.title(window).lower(),"Close tab")
    press("ctrl","q")
    assert proc.wait(timeout=6)==0


def settings():
    fields=[
        ["show-document-info","open-in","folder-files","open-quickly-scope","outline-rail-levels","paper-size","remote-images"]+
        ([] if win else ["menu-bar-icon"]),
        ["appearance","theme-light","theme-dark","reading-style"],
        ["reading-font-family","reading-font-size","reading-line-height","content-width",
         "writing-font-family","writing-font-size","writing-line-height","writing-content-width",
         "code-font-family","code-font-size","code-line-height","code-content-width"],
        ["mode","autosave","source-wrap","source-line-numbers","spellcheck"],
    ]
    press("ctrl","comma")
    def value(name):
        return next((line.split("=",1)[1].strip() for line in config.read_text().splitlines()
                     if line.split("=",1)[0].strip()==name and "=" in line),None)
    for i,group in enumerate(fields):
        if i:
            press("Tab")
        for name in group:
            press("Down")
            prior=value(name)
            press("Right")
            after=until(lambda: value(name) if value(name)!=prior else None,"Cannot change "+name)
            print("Keyboard",name,after,flush=True)
            press("Left")
            undo=until(lambda:value(name) if value(name)!=after else None,"Cannot reverse "+name)
            assert not prior or prior==undo,(name,prior,undo)
        ui.shot(window).save(out/f"section-{i}.png")
    press("Escape")
    press("ctrl","q")
    assert proc.wait(timeout=6)==0


for check in (verify_keys,settings):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp).resolve()
        config=root/"config"
        config.write_text("appearance = dark\ntab-style = top\nautosave = false\nui-motion = off\n")
        # Open Quickly deliberately excludes an entire home directory.
        notes=root/"Notes"
        notes.mkdir()
        note=notes/"North.md"
        raw="# North\n\nThe coast is clear."
        note.write_bytes(raw.encode())
        (notes/"South.md").write_text("# South")
        env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=tmp,SIMPLEMD_BLOOD_SCALE="1",LANG="C.UTF-8")
        proc=subprocess.Popen([exe,note],cwd=root,env=env)
        window=None
        try:
            window=until(lambda:ui.find(proc.pid),"launch",12)
            ui.focus(window)
            until(lambda:ui.active(window) and "north" in ui.title(window).lower(),"title")
            ui.resize(window,840,600)
            time.sleep(.4)
            check()
            assert note.read_bytes()==raw.encode()
            print(check.__name__,"passed",flush=True)
        except Exception:
            traceback.print_exc()
            failures.append(check.__name__)
            if window and proc.poll() is None and ui.active(window):
                ui.shot(window).save(out/(check.__name__+".png"))
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
assert not failures,failures
