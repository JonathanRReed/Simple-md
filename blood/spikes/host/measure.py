"""Run inside mac-slot after build.sh and floor.sh. Keep each window short."""
import itertools
import os
from pathlib import Path
import subprocess as sp
import sys

assert os.getenv("MAC_SLOT_HELD")
os.chdir(Path(__file__).parent)
out = Path("build")/sys.argv[1]
out.mkdir(exist_ok=True)
log = (out/"samples").open("w", buffering=1)
def load():
    print("load", *os.getloadavg(), file=log)

def run(app, **flags):
    print("run", app, *flags, file=log)
    env = dict(os.environ, **{k:str(v) for k,v in flags.items()})
    p = sp.Popen(["build/launch", f"build/{app}"], env=env, stdin=sp.PIPE, stdout=sp.PIPE, text=True)
    try:
        if "INSPECT" in flags:
            for line in p.stdout:
                print(line, end="", file=log)
                if line.startswith("mem ready "):
                    for tool in ["footprint", "vmmap -summary", "heap"]:
                        name = app + ("-head" if "HEADLESS" in flags else "-live") + "." + tool.split()[0]
                        with (out/name).open("w") as f:
                            result = sp.run([*tool.split(),str(p.pid)], stdout=f, stderr=sp.STDOUT, timeout=2)
                            print("inspect", name, result.returncode, file=log)
                    break
        data = p.communicate("\n", timeout=6)[0]
        print(data, end="", file=log)
        assert p.returncode == 0 and data.count("key ") == flags.get("KEYS",0), (flags,p.returncode)
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()

load()
apps = ["probe", "floor"] if len(sys.argv)<3 else sys.argv[2:]
for args in ([], ["3"]):
    print("queue", *args, file=log)
    sp.run(["build/cost", *args], stdout=log, check=True)
for app in apps:
    for extra in [dict(HEADLESS=1),{}]:
        for i in range(3):
            run(app, MEM=1, **extra, **({"INSPECT":1} if i==0 else {}))
    run(app, IDLE=1)
    if app != "floor":
        run(app, IDLE=1,TWO=1)
load()
for i in range(20):
    for app in apps[::1 if i%2==0 else -1]:
        run(app)
load()
for app in apps:
    for bits in itertools.product([False,True], repeat=3):
        extra = {k:1 for k,b in zip(["DOUBLE","WAIT","HOLD"],bits) if b}
        if app == "floor" and extra: continue
        if os.getenv("SHORT") and extra: continue
        for _ in range(2):
            run(app, KEYS=100, **extra)
        load()
