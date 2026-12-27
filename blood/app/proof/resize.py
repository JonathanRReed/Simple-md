"""Run three 120 Hz sweeps per renderer, through the app's fence."""
import os
from pathlib import Path
import subprocess
import sys

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
root = Path(__file__).resolve().parents[2]
with (exe.parent/"resize.txt").open("w") as out:
    for i in range(3):
        for mode in ("cpu","metal") if i%2==0 else ("metal","cpu"):
            env = dict(os.environ,CASE="resize",RESIZE_DRAW=mode)
            subprocess.run([root/"tools/proofs",exe,"life.py"],check=True,env=env)
            log = exe.parent/"life-resize.log"
            log.rename(exe.parent/f"{mode}-{i}.txt")
            rows = []
            stamps = {}
            for line in (exe.parent/f"{mode}-{i}.txt").read_text().splitlines():
                if line.startswith("phase "):
                    _,k,t = line.split()
                    stamps[int(k)] = int(t)
                if not line.startswith("resize "): continue
                end,wake,resized,submit,start = map(int,line.split()[1:])
                phases = [wake,resized-wake,stamps[0]-start-resized]
                phases += [stamps[b]-stamps[a] for a,b in zip(sorted(stamps),sorted(stamps)[1:])]
                phases += [start+submit-stamps[6],end-submit]
                rows.append([t/1e6 for t in [end,submit,*phases]])
                stamps = {}
            assert len(rows)==120
            # In order: fence, submit, wake lag, resize call, AppKit poll,
            # desk/layout, backend phases, service tail and fence wait.
            # CPU backend phases: preparation, acquire, paint, layers and flush.
            print(mode,i,os.getloadavg(),"p95",*[round(sorted(col)[113],3) for col in zip(*rows)],
                  "late",sum(r[0]>1000/120 for r in rows),"worst",*max(rows),file=out,flush=True)
