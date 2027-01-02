"""Paired, headless 5 MB reader survey and first viewport layout, without PNG encoding."""
import os
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    home=root/"profile"
    home.mkdir()
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu")
    raw=("# Checking tide charts\n\n"
         "Keep sample readings in `tests/fixtures` and compare the current forecast with the station log.\n\n"
         "- Use `local time` for every label in the chart.\n"
         "- Compare the two dates before you commit the changes.\n\n").encode()
    note=root/"Long.md"
    note.write_bytes((raw*(5000000//len(raw)+1))[:5000000])
    binaries=[Path(p).resolve() for p in sys.argv[1:3]]
    print("load",os.getloadavg(),flush=True)
    for width in [1084,404]:
        samples={p:[] for p in binaries}
        for n in range(12):
            for exe in (binaries if n%2==0 else reversed(binaries)):
                r=subprocess.run([exe,"--headless-render",note,root/"frame.png","--width",str(width),"--height","704"],
                                 env=env,capture_output=True,text=True,timeout=18,check=True)
                m=re.search(r"survey (\d+) layout (\d+)",r.stderr)
                assert m,r.stderr
                if n: samples[exe].append(tuple(map(int,m.groups())))
        for exe,rows in samples.items():
            print(width,exe.name,"median survey/layout us",*map(statistics.median,zip(*rows)),rows,flush=True)
    print("load",os.getloadavg())
