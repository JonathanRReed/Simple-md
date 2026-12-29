"""Run from blood under mac-slot. Time headless drive steps, including settling.
Peak RSS covers the entire drive, in bytes. The first open excludes process launch. Input samples include the app loop.
Pass a previous instrumented bench-app to alternate the order for eleven pairs.
"""
import hashlib
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile

assert os.getenv("MAC_SLOT_HELD")
root = Path.cwd()
app = root/"app"
subprocess.run([app/"alone", "check", "app"], check=True)
project = Path(os.getenv("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))
mirror = project/"cache/alone"/hashlib.sha1(str(app).encode()).hexdigest()[:12]
driver = mirror/"app/drive.blood"
original = driver.read_text()
timed = original.replace("if short { 0.001 } else { 0.01 }", "if short { 0.001 } else { 0.0001 }")
timed = timed.replace("        let ok = d.play", "        let started = ui.WindowHost.now_ns()\n        let ok = d.play")
timed = timed.replace('        if what == "say" ||', '''        std.sys.Stdio.eprintln("timing $what ${ui.WindowHost.now_ns()-started}")
        if what == "say" ||''')
try:
    driver.write_text(timed)
    subprocess.run([root/"bloodw", "build", "app.main", "--release", "-o", "bench-app"], cwd=mirror, check=True)
finally:
    driver.write_text(original)
candidate = mirror/"bench-app"
binaries = [Path(sys.argv[1]).resolve(), candidate] if len(sys.argv)>1 else [candidate]
samples = {exe: {"open": [], "scroll": [], "type": [], "peak_rss": []} for exe in binaries}


def prepare(base, sample):
    # The edit guard also owns draft recovery. A new profile alone would
    # reopen the previous run's unsaved edit before the next timed open.
    base.mkdir()
    note = base/"trail.md"
    note.write_bytes(b"# Ferry\n\n"+sample)
    scroll = base/"scroll.md"
    scroll.write_bytes((sample*(5_000_000//len(sample)+1))[:5_000_000])
    edit = base/"edit.md"
    edit.write_text(("a"*998+"\n\n")*10)
    steps = base/"steps"
    steps.write_text(f"open {note}\nat Ferry\nopen {scroll}\n"+"scroll -72\n"*120+
                     f"open {edit}\nmenu 51\n"+"type z\n"*80+"say\n")
    return steps


sample = Path("spikes/page/sample.md").read_bytes()
with tempfile.TemporaryDirectory() as folder:
    print("initial load",os.getloadavg(),flush=True)
    for i in range(11 if len(binaries)>1 else 7):
        for exe in binaries if i%2==0 else reversed(binaries):
            base = Path(folder).resolve()/f"run-{binaries.index(exe)}-{i}"
            steps = prepare(base, sample)
            profile = base/"profile"
            env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(base),
                       SIMPLEMD_BLOOD_DRAW="cpu")
            res = subprocess.run(["/usr/bin/time","-l",exe,"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=18)
            assert res.returncode==0,res.stderr[-600:]
            rss = [int(line.split()[0]) for line in res.stderr.splitlines() if "maximum resident set size" in line]
            assert len(rss)==1,res.stderr[-600:]
            samples[exe]["peak_rss"].append(rss[0])
            for key,n in (("open",1),("scroll",120),("type",80)):
                times = [int(line.split()[2])/1e6 for line in res.stderr.splitlines()
                         if line.startswith(f"timing {key} ")]
                assert len(times)==(3 if key=="open" else n),res.stderr[-600:]
                value = times[0] if n==1 else sorted(times)[int(.95*n)-1]
                samples[exe][key].append(value)
    for exe,values in samples.items():
        for key,series in values.items():
            print(exe.name,key,statistics.median(series),series)
    print("final load",os.getloadavg())
