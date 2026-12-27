"""Run from blood under mac-slot. Time headless drive steps, including settling.
The first open excludes process launch. Input samples include the app loop.
"""
import hashlib
import os
from pathlib import Path
import statistics
import subprocess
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
exe = mirror/"bench-app"
with tempfile.TemporaryDirectory() as folder:
    base=Path(folder).resolve()
    sample=Path('spikes/page/sample.md').read_bytes()
    note=base/'trail.md'
    note.write_bytes(b'# Ferry\n\n'+sample)
    scroll=base/'scroll.md'
    scroll.write_bytes((sample*(5000000//len(sample)+1))[:5000000])
    edit=base/'edit.md'
    edit.write_text(('a'*998+'\n\n')*10)
    vals={k:[] for k in ('open','scroll','type')}
    for i in range(7):
        steps=base/'steps'
        steps.write_text(f"open {note}\nat Ferry\nopen {scroll}\n"+'scroll -72\n'*120+f"open {edit}\nmenu 51\n"+'type z\n'*80+'say\n')
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(base/str(i)),SIMPLEMD_BLOOD_EDIT_ONLY=str(base),SIMPLEMD_BLOOD_DRAW="cpu")
        res=subprocess.run([exe,'--headless-drive',steps],env=env,capture_output=True,text=True,timeout=18)
        assert res.returncode==0,res.stderr[-600:]
        for k,n in zip(vals,(1,120,80)):
            times=[int(s.split()[2])/1e6 for s in res.stderr.splitlines() if s.startswith('timing '+k+' ')]
            assert len(times)==(3 if k=="open" else n), res.stderr[-600:]
            vals[k].append(sorted(times[:n])[int(.95*n)-1 if n>1 else 0])
    for k,v in vals.items():print(k,statistics.median(v),v,'load',os.getloadavg())
