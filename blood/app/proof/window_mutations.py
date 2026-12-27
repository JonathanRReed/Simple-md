"""Build one private executable with independently selectable omissions for tools/proofs."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from instrument import candidate

assert os.environ.get("MAC_SLOT_HELD")
root=Path(__file__).resolve().parents[2]
app=root/"app"
cache=Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
subprocess.run([app/"alone","check","app"],check=True)
with candidate(mirror) as stage:
    def patch(path,old,new):
        f=stage/"app/native"/path
        s=f.read_text()
        assert old in s
        f.write_text(s.replace(old,new,1))
    patch("find.inc","if (bar.words.state) pattern", 'if (!getenv("OMIT_WORDS") && bar.words.state) pattern')
    patch("find.inc","scan.scoped = bar.selection.state;", 'scan.scoped = !getenv("OMIT_SCOPE") && bar.selection.state;')
    patch("find.inc","if (sm_expand(host))", 'if (!getenv("OMIT_GROUPS") && sm_expand(host))')
    patch("find.inc","if (!bar.scan || bar.words.state", 'if (getenv("OMIT_NEAR") || !bar.scan || bar.words.state')
    patch("review.inc","if (!window || !n) return;", 'if (getenv("OMIT_SPELL") || !window || !n) return;')
    subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
    shutil.copy(stage/"probe",root/"build/omissions")
