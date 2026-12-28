"""Use only generated notes and an isolated Xvfb profile."""
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time

assert os.environ["SIMPLEMD_XVFB"]=="1"
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    home=root/"profile"
    home.mkdir()
    config=home/"config"
    config.write_text("appearance=light\nautosave=false\n")
    note=root/"Settings.md"
    note.write_text("# Crossing\n\nAt noon.")
    env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_SCALE="1")
    p=sp.Popen([sys.argv[1],note],env=env)
    def tool(*args):
        return sp.check_output(["xdotool",*map(str,args)],timeout=6,text=True).strip()
    def click(x,y):
        tool("mousemove","--window",wid,x,y,"click",1)
        time.sleep(.15)
    try:
        wid=tool("search","--onlyvisible","--sync","--name","Crossing").splitlines()[0]
        tool("windowfocus",wid)
        assert "Can't save" in tool("getwindowname",wid)
        time.sleep(.3)
        tool("key","ctrl+comma")
        time.sleep(.25)
        for tab,fields in enumerate([
                ["appearance","theme-light","theme-dark",None,"paper-size","open-in","folder-files",
                 "open-quickly-scope","show-document-info","menu-bar-icon"],
                ["reading-font-family","reading-font-size","reading-line-height","content-width",
                 "writing-font-family","writing-font-size","writing-line-height","writing-content-width","outline-rail-levels"],
                ["mode","source-wrap","source-line-numbers","spellcheck","code-font-family","code-font-size",
                 "code-line-height","code-content-width","remote-images",None]]):
            click(281+tab*124,220)
            for i,key in enumerate(fields):
                if not key: continue
                before=config.read_text()
                click(634,259+i*37)
                after=config.read_text()
                assert key in after and before!=after,(tab,i,key,after)
        before=config.read_text()
        click(634,259+9*37)
        assert config.read_text()==before
        tool("key","Escape")
        assert note.read_text()=="# Crossing\n\nAt noon."
        print("All three settings pages changed the chosen profile. Autosave stayed off.")
    finally:
        p.terminate()
        p.wait(timeout=6)
