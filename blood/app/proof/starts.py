"""Run through tools/proofs build/measure starts.py after READER_PAINT=prepare."""
from pathlib import Path
import os
import statistics
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[2]
out = Path(sys.argv[1]).resolve()
assert os.environ["MAC_SLOT_HELD"]
subprocess.run(["clang","-Wall","-Wextra","-Werror","-O2","-fobjc-arc","-framework","AppKit",
                "-framework","QuartzCore",root/"app/proof/floor.m","-o",out/"floor"],check=True)
(out/"steps").write_text("cold "+str(root/"spikes/page/sample.md"))
order = os.environ.get("STARTS","floor probe").split()
rows = {name:[] for name in order}
with (out/"starts.txt").open("w") as report:
    for i in range(40):
        for name in (order if i%2==0 else reversed(order)):
            log = out/f"{name}-{i}.log"
            exe = out/("probe" if name in ("metal","warm","defer") else name)
            with tempfile.TemporaryDirectory(dir=out) as folder:
                env = dict(os.environ,SIMPLEMD_BLOOD_HOME=folder,SMD_REPORT=str(log),SMD_STAGES="1",
                           SIMPLEMD_BLOOD_DRAW="metal" if name=="metal" else "cpu")
                if name=="warm": env["SMD_PREPARE_PAGE"]="1"
                if name=="defer": env["SMD_DEFER"]="1"
                subprocess.run([root/"tools/proofs",exe,"paint_window.py"],env=env,check=True)
            marks = {}
            for line in log.read_text().splitlines():
                k,*v = line.split()
                if k=="spawn": spawn=int(v[0])
                if k=="readable": total=(int(v[0])-spawn)/1e6
                if k=="floor": times=[(int(t)-spawn)/1e6 for t in v]
                if k=="mark": marks.setdefault(int(v[0]),float(v[1]))
            if name!="floor":
                times=[total-marks[6]+marks[k] for k in (0,15,28,31,32,16,18,19,22)]
            row=[total]+[b-a for a,b in zip([0]+times,times+[total])]
            if all(k in marks for k in (36,37,38,39)):
                row.extend(marks[b]-marks[a] for a,b in zip((19,36,37,38,39),(36,37,38,39,22)))
            if name=="metal": assert "device request" in log.read_text() and "shader request" in log.read_text()
            else: assert "device request" not in log.read_text() and "shader request" not in log.read_text()
            rows[name].append(row)
            print(name,i,os.getloadavg()[0],*row,file=report,flush=True)
    for name,runs in rows.items():
        print(name,"median",*[round(statistics.median(v),3) for v in zip(*runs)],file=report)
        if "probe" in rows:
            diff=[a[0]-b[0] for a,b in zip(rows["probe"],runs)]
            print(name,"paired saving",statistics.median(diff),"wins",sum(x>0 for x in diff),file=report)
