"""Run inside mac-slot from blood. Disable one command at a time in a private build."""
import hashlib
import os
from pathlib import Path
import subprocess

import discard

assert os.environ["MAC_SLOT_HELD"]
os.environ.setdefault("WAIT","30")
root = Path.cwd()
app = root/"app"
exe = root/"build/disabled"
cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))
stage = cache/"cache/alone"/hashlib.sha1(str(app).encode()).hexdigest()[:12]

def patch(name, before, after):
    file = stage/"app"/name
    source = file.read_text()
    assert before in source
    file.write_text(source.replace(before,after,1))

subprocess.run([app/"alone","check","app"],check=True)
try:
    patch("native.blood","    fn start(",
          '    fn disabled(tag: i32) -> u32 = "sm_disabled"\n    fn start(')
    with (stage/"app/native/app.m").open("a") as out:
        out.write("""
uint32_t sm_disabled(int32_t tag) {
    const char *value = getenv("OMIT");
    return value && atoi(value) == tag;
}
""")
    source = (stage/"app/input.blood").read_text()
    line = next(line for line in source.splitlines() if line.startswith("pub fn Desk.command("))
    patch("input.blood",line,line+"\n    if Mac.disabled(tag) != 0 { return }")
    discard.install(stage)
    subprocess.run([root/"bloodw","build","app.main","--release","-o",exe],cwd=stage,check=True)
finally:
    subprocess.run([app/"alone","check","app"],check=True)

subprocess.run(["tools/proofs",exe,"discard.py"],check=True)
subprocess.run(["tools/proofs",root/"build/simplemd-blood","config-files.py","project-links"],check=True)
cases = {
    "editor": [50,54,55,62,63,73], "actions": [75,53,74,71,56,58],
    "navigation": [30,31,11,70], "picker": [35,36,37,40,38],
    "review": [44,39,90], "tables": [86,85], "viewer": [49],
    "patterns": [87,15], "links": [98], "output": [46,47], "split": [92,93],
    "typography": [48,20,22,9], "outline-zen": [94,34], "settings.py": [97],
}
hits = 0
for name,tags in cases.items():
    for tag in tags:
        run = subprocess.run(["tools/proofs",exe,name],env=dict(os.environ,OMIT=str(tag)),
                             capture_output=True,text=True)
        output = (run.stdout+run.stderr).strip()
        if "stayed in front" in output:
            raise SystemExit(output)
        failed = run.returncode == 1 and "active 1" not in output and "FAIL "+name in output
        print(name,tag,"RED" if failed else "RECHECK",output[-200:],flush=True)
        hits += failed
assert hits >= 30, hits
