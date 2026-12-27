"""Run via tools/proofs DIR look_cost.py with prepared probe and typing executables."""
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
root = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1]).resolve()
sample = (root/"spikes/page/sample.md").read_bytes()
with tempfile.TemporaryDirectory(dir=out) as folder, (out/"cost.txt").open("w") as report:
    tmp = Path(folder)
    notes = [tmp/f"Trail {i}.md" for i in range(10)]
    for i, note in enumerate(notes):
        note.write_bytes(f"# Trail {i}\n\n".encode()+sample)
    scroll = tmp/"scroll.md"
    scroll.write_bytes((sample*(5000000//len(sample)+1))[:5000000])
    note = tmp/"edit.md"
    note.write_bytes(((b"needle "+b"The cabin stood at the far side of the lake. "*30)[:998]+b"\n\n")*10)
    steps = out/"steps"
    for backend in ("cpu","metal"):
        def run(mode, i, commands):
            log = out/f"{backend}-{mode}-{i}.log"
            if os.getenv("LOOK_RESUME") and log.exists():
                old = log.read_text()
                end = {"cold":"mark 7 ", "tabs":"switch ", "scroll":"mark 12 ", "key":"fresh 2 finished"}[mode]
                if end in old and not any(bad in old for bad in ("active 1","dropped","command buffer failed")):
                    return [line.split() for line in old.splitlines() if line]
            env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(tmp/log.stem), SIMPLEMD_BLOOD_EDIT_ONLY=str(tmp),
                       SIMPLEMD_BLOOD_DRAW=backend, SMD_REPORT=str(log))
            steps.write_text(commands)
            if mode!="key": env.pop("SIMPLEMD_BLOOD_EDIT_ONLY")
            if mode=="cold":
                result=subprocess.run([root/"tools/proofs",out/"probe","paint_window.py"],env=env,capture_output=True,text=True)
                assert not result.returncode, result.stdout+result.stderr
            else:
                exe,flag = ("typing","--headless-drive") if mode=="key" else ("probe","--window-drive")
                with log.open("w") as stream:
                    status = subprocess.run([root/"tools/when-free",out/exe,flag,steps],env=env,stderr=stream,timeout=20)
                assert not status.returncode, log.read_text()[-500:]
            text = log.read_text()
            assert "dropped" not in text and "command buffer failed" not in text and "active 1" not in text, text[-500:]
            return [line.split() for line in text.splitlines() if line]
        def save(label, values):
            print(backend,label,statistics.median(values),values,"load",os.getloadavg(),file=report,flush=True)
        starts=[]
        for i in range(7):
            data=run("cold",i,"cold "+str(notes[0]))
            marks={row[0]:int(row[1]) for row in data if row[0] in ("spawn","readable")}
            starts.append((marks["readable"]-marks["spawn"])/1e6)
        save("start",starts)
        data=run("key",0,f"open {note}\nmenu 51\nmeasure fresh")
        save("key-p95",[int(row[-2])/1e6 for row in data if row[0]=="fresh" and row[2]=="finished"])
        frames=[]
        for i in range(2):
            data=run("scroll",i,"scroll "+str(scroll))
            times=sorted(int(row[1])/1e6 for row in data if row[0]=="frame")
            assert len(times)==120
            frames.append(times[113])
        save("scroll-p95",frames)
        memory=[]
        for i in range(3):
            data=run("tabs",i,"tabs "+"\n".join(map(str,notes)))
            memory.append(next(float(row[3]) for row in data if row[:2]==["mark","26"]))
        save("tabs",memory)
    steps.unlink()
