"""Time the guarded app loop in a private instrumented build."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from instrument import candidate
import sys

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
app = root/"app"
subprocess.run([app/"alone","check","app"], check=True)
mirror = cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
with candidate(mirror) as stage:
    def patch(name,old,new):
        p = stage/"app"/name
        s = p.read_text()
        assert old in s, old
        p.write_text(s.replace(old,new,1))
    shutil.copy(app/"proof/editor_measure.in",stage/"app/editor_measure.blood")
    patch("native/app.m","#include <fcntl.h>",'#include <fcntl.h>\n#include "measure.inc"')
    patch("native.blood","fn start(", 'fn mark(stage: u32) = "sm_mark"\n    fn start(')
    patch("drive.blood","let ok = d.play",'''if what == "measure" {
            std.hot.box_put<Desk>(id, move d)
            measure_editor(id,mut papers,jobs,news,io,rest)
            continue
        }
        let ok = d.play''')
    exe = stage/"probe"
    subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
    if len(sys.argv)>1 and sys.argv[1] == "many":
        subprocess.run([sys.executable,app/"proof/many.py",exe,"measure"],check=True)
        sys.exit(0)
    if len(sys.argv)>1 and sys.argv[1] == "calm":
        for name in ["live","first","second"]:
            path = stage/name
            path.mkdir()
            shutil.copy(app/"proof"/f"{name}.md",path/"note.md")
            (path/"steps").write_text(f"open {path}/note.md\nmenu 51\nmeasure calm\n")
            print(name,os.getloadavg(),flush=True)
            subprocess.run([exe,"--headless-drive",path/"steps"],check=True,
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(path/"settings"),SIMPLEMD_BLOOD_EDIT_ONLY=str(path)))
        sys.exit(0)
    if len(sys.argv) > 1:
        for seed in (list(map(int,sys.argv[2:])) or [17,51,227,1229]):
            path = stage/str(seed)
            path.mkdir()
            (path/"steps").write_text(f"menu 51\nmeasure random {seed} {int(sys.argv[1])}\n")
            print("seed",seed,"load",os.getloadavg(),flush=True)
            subprocess.run([exe,"--headless-drive",path/"steps"],check=True,
                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(path/"settings"),SIMPLEMD_BLOOD_EDIT_ONLY=str(path)))
        sys.exit(0)
    for size in [5,50,4]:
        path = stage/str(size)
        path.mkdir()
        para = (b"needle " + b"The cabin stood at the far side of the lake. "*30)[:998]+b"\n\n"
        (path/"note.md").write_bytes(para * (size*1000))
        steps = ["open "+str(path/"note.md"),"menu 51","measure fresh","measure switch"]
        if size == 5:
            steps.append("measure idle")
        steps += ["measure age","measure edited","measure paste"]
        if size == 4:
            (path/"note.md").write_bytes(b"needle in a line.\n\n"*50_000)
            steps = [steps[0], steps[1], "measure replace"]
        (path/"steps").write_text("\n".join(steps))
        print("size", (path/"note.md").stat().st_size, "bytes load",os.getloadavg(),flush=True)
        subprocess.run([exe,"--headless-drive",path/"steps"],check=True,
            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(path/"settings"),SIMPLEMD_BLOOD_EDIT_ONLY=str(path)))
