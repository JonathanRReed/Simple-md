"""Alternate two instrumented builds. Each 120-key run has its own window guard."""
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys

assert os.environ["MAC_SLOT_HELD"]
root=Path(__file__).resolve().parents[2]
out=root/"build"
versions=sys.argv[1:]
assert len(versions)==2
groups={}
for j in range(int(os.getenv("PAIRS","3"))):
    for n,size in enumerate((10240,10485760)):
        for name in (versions if (n+j)%2==0 else versions[::-1]):
            exe=out/(name+"-keys")
            env=dict(os.environ,KEY_BINARY=exe.name,SIMPLEMD_BLOOD_DRAW="cpu",KEY_CASE=f"{size} 900 2x light")
            subprocess.run([root/"tools/proofs",exe,"../../pkg/paint/keys.py"],check=True,env=env)
            log=(out/"keys.log").read_text()
            (out/f"{name}-{size}-{j}.txt").write_text(log)
            rows=[list(map(int,line.split()[2:])) for line in log.splitlines() if line.startswith("frame 0 ")]
            assert len(rows)==40
            groups.setdefault((name,size),[]).extend(rows)
            print(name,size,j,os.getloadavg()[0],sorted(row[1] for row in rows)[37]/1e6,flush=True)
for key,rows in groups.items():
    for kind,col in zip(("submit","complete","before draw"),zip(*rows)):
        print(*key,kind,len(rows),round(statistics.median(col)/1e6,3),
              round(sorted(col)[math.ceil(len(rows)*.95)-1]/1e6,3))
