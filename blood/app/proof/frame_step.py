"""Run under heavy with BASE, CANDIDATE and a directory for the 2x frames.
Only --headless-drive and detached AppKit controls. Idle counts are app timers.
"""
from pathlib import Path
import os
import re
from statistics import median
import subprocess
import sys
import tempfile
import time

from PIL import Image, ImageChops

NOTE = """# Working on Tidepool

Tidepool plots a day of tides for each harbor. It keeps a local copy of the readings so the chart works offline.

## Before you edit

- Read the [data format](docs/format.md) before changing the importer.
- Keep sample readings in `tests/fixtures`.
- Use **local time** for every label on the chart.

## Checking a change

Run the full test suite before you open a pull request.

> Low tide can fall on a different day in UTC. Check both dates.

Compare the new chart with the stored snapshot.
"""


def profile(root, dark, width, height):
    home=root/"home"
    home.mkdir()
    (home/"state").write_text(f"window = 0 0 {width} {height}\n")
    (home/"config").write_text("ui-motion=off\nautosave=false\nappearance="+("dark" if dark else "light")+"\n")
    return dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_BLOOD_TEST_ACCENT="1")


def run(exe):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        note=root/"AGENTS.md"
        note.write_text(NOTE)
        env=profile(root,True,1100,760)
        steps=root/"steps"
        steps.write_text(f"open {note}\ndrawn-block Tidepool\nsay\nreader-idle\nstay 1000\nhold-for-writer\n")
        t0=time.monotonic_ns()
        with subprocess.Popen([exe,"--headless-drive",steps],stderr=subprocess.PIPE,text=True,env=env) as proc:
            try:
                ms=None
                for line in proc.stderr:
                    if line.startswith("windows ") and "ready true" in line:
                        ms=(time.monotonic_ns()-t0)/1e6
                    if line.startswith("stayed, "):
                        timers=int(re.search(r"(\d+) timers",line).group(1))
                        break
                else:
                    raise RuntimeError("Did not reach idle")
                assert ms
                rss=int(subprocess.check_output(["/bin/ps","-o","rss=","-p",str(proc.pid)]))
                (root/".writer-done").touch()
                assert proc.wait(timeout=5)==0
                return ms,rss,timers
            finally:
                if proc.poll() is None:
                    proc.kill()


def costs(base,exe):
    print("load",os.getloadavg(),flush=True)
    data={base:[],exe:[]}
    for i in range(12):
        for binary in (data if i%2==0 else reversed(data)):
            val=run(binary)
            print(i,binary.name,*val,flush=True)
            if i: data[binary].append(val)
    for binary,samples in data.items():
        print(binary.name,binary.stat().st_size,*map(median,zip(*samples)),"max timers",max(i[2] for i in samples))
    print("load",os.getloadavg())


def frame(exe,tool,out,name,dark,mode,width=1100,filename="AGENTS.md"):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        env=profile(root,dark,width-16,704)
        note=root/filename
        note.write_text(NOTE)
        page=root/"page.png"
        steps=root/"steps"
        steps.write_text(f"open {note}\nmenu {(187,59,84,51)[mode]}\nreader-idle\nshot {page}\n")
        subprocess.run([exe,"--headless-drive",steps],env=env,timeout=10,check=True)
        with Image.open(page) as image:
            rgb=image.convert("RGB")
        assert rgb.size==(2*(width-16),1408)
        paper=rgb.getpixel((10,10))
        ink=(237,231,220) if dark else (29,27,24)
        # Read the test accent back from the actual Editorial link underline.
        # The source view has no such link, so use the matching Read frame.
        if mode==0:
            colors=rgb.getcolors(100000)
            accent=max((n,c) for n,c in colors if c[0]-c[2]>60)[1]
            accents[dark]=accent
        rim=tuple(round(x*.72) if dark else round(.91*x+.09*y) for x,y in zip(paper,ink))
        path=out/(name+".png")
        subprocess.run([tool,page,path,bytes(rim).hex(),bytes(ink).hex(),bytes(accents[dark]).hex(),
                        str(int(dark)),str(mode),filename],env=env,timeout=8,check=True)
        with Image.open(path) as result:
            assert result.size==(width*2,1520)
            inner=result.convert("RGB").crop((48,128,width*2-48,1472))
            assert not ImageChops.difference(inner,rgb.crop((32,32,rgb.width-32,1376))).getbbox()
            assert result.getpixel((6,260))[:3]==rim
        print(name,"2x page matches")


if __name__=="__main__":
    assert os.environ["MAC_SLOT_HELD"]
    base,exe,out=map(lambda p:Path(p).resolve(),sys.argv[1:4])
    out.mkdir(exist_ok=True,parents=True)
    accents={}
    with tempfile.TemporaryDirectory() as tmp:
        tool=Path(tmp)/"controls"
        subprocess.run(["clang","-fobjc-arc","-framework","Cocoa","-framework","QuartzCore",
                        Path(__file__).with_name("frame_mac.m"),"-o",tool],check=True)
        frame(exe,tool,out,"read-light",False,0)
        frame(exe,tool,out,"read-dark",True,0)
        frame(exe,tool,out,"long-name",True,0,filename="Tidepool station readings and sample charts for the north coast before the winter survey, with notes on daylight saving time and missing observations.md")
        frame(exe,tool,out,"narrow",False,0,480)
        for mode,name in enumerate(["live","side","source"],1):
            frame(exe,tool,out,name,True,mode)
    costs(base,exe)
