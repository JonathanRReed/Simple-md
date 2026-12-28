"""tools/proofs "$PWD/build" ../../pkg/paint/launch.py with variants in STARTS."""
import ctypes
import math
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
root=Path(sys.argv[1])
lib=ctypes.CDLL(None)
lib.mach_absolute_time.restype=ctypes.c_uint64
ratio=(ctypes.c_uint32*2)()
assert lib.mach_timebase_info(ratio)==0
case=os.getenv("NOTE","plain")
order=os.environ["STARTS"].split()
count=int(os.getenv("PAIRS","20"))
fields={"entry":(-1,0),"settings":(2,3),"fonts":(6,7),"theme":(4,5),
        "app":(10,11),"finish":(12,13),"window":(14,15),"attach":(15,16),
        "sidebar":(17,18),"layout":(19,20),"draw":(21,22),"menus":(25,26),
        "recents":(27,28),"readable":(-1,23)}
def run(name,index):
    bundle,draw=name.split("-")
    binary=root/(bundle+".app")/"Contents/MacOS/simplemd-blood"
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        path=Path(tmp)
        note=path/"start.md"
        if case=="moon": note.write_bytes((root.parent/"spikes/page/sample.md").read_bytes())
        else:
            length={"plain":1300,"large":5000000}[case]
            line=b"The cabin stands beside the lake.\n\n"
            note.write_bytes((line*(1+length//len(line)))[:length])
        steps=path/"steps"
        steps.write_text("launch-probe")
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/profile",SIMPLEMD_BLOOD_EDIT_ONLY=tmp,STAGES="1")
        if draw=="default": env.pop("SIMPLEMD_BLOOD_DRAW",None)
        else: env["SIMPLEMD_BLOOD_DRAW"]=draw
        args=[binary,"--window-drive",steps,note]
        start=lib.mach_absolute_time()*ratio[0]//ratio[1]
        p=subprocess.run(args,capture_output=True,text=True,timeout=7,env=env)
        log=p.stderr
        (root/f"{case}-{name}-{index}.log").write_text(f"spawn {start}\n"+log)
        assert not p.returncode,log[-500:]
        assert ("metal device" in log)==(draw=="metal")
        stamps={-1:start}
        for line in log.splitlines():
            if line.startswith("time "):
                _,k,v=line.split()
                stamps.setdefault(int(k),int(v))
        assert stamps[22]<=stamps[23]
        result={k:(stamps[b]-stamps[a])/1e6 for k,(a,b) in fields.items()}
        result["peak"]=max(int(s.split()[1]) for s in log.splitlines() if s.startswith("peak "))/1048576
        return result

out=root/(case+"-launch.jsonl")
results={name:[] for name in order}
out.write_text("")
(root/(case+"-summary.txt")).write_text("")
for i in range(count):
    for name in (order if i%2==0 else reversed(order)):
        results[name].append(run(name,i))
        with out.open("a") as stream:
            print(json.dumps(dict(name=name,index=i,load=os.getloadavg()[0],**results[name][-1])),file=stream)
for name,runs in results.items():
    for k in runs[0]:
        v=[r[k] for r in runs]
        with (root/(case+"-summary.txt")).open("a") as stream:
            print(name,k,round(statistics.median(v),3),round(sorted(v)[math.ceil(.95*len(v))-1],3),file=stream)
