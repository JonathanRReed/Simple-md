"""Use mac-slot to build a private driver and exercise the real editor command path."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from instrument import candidate

root=Path(__file__).resolve().parents[2]
app=root/"app"
assert os.environ.get("MAC_SLOT_HELD")
cache=Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
mirror=cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
exe=root/"build/trials"
if sys.argv[1]=="build":
    subprocess.run([app/"alone","check","app"],check=True)
    with candidate(mirror) as stage:
        with (stage/"app/typing.blood").open("a") as sink: sink.write((app/"proof/transactions.in").read_text().split("namespace app")[1])
        p=stage/"app/drive.blood"
        p.write_text(p.read_text().replace('        if what == "benchmark-picker" {','''        if what=="trial" || what=="modal-trial" {
            let d=std.hot.box_take<Desk>(id)
            assert steps_private(d) && papers.len()==1
            if what=="trial" { transactions(mut d.panes[0],mut papers[0].writing[0],mut d.office,rest) }
            else { modal_trial(mut d.panes[0],mut papers[0].writing[0],mut d.office,rest) }
            std.hot.box_put<Desk>(id,move d)
            continue
        }
        if what == "benchmark-picker" {''')+'\npriv fn steps_private(d: Desk) -> bool { d.office.headless && d.office.guard.ends_with("/session-proof") }\n')
        p=stage/"pkg/session/session.blood"
        # Rebuild the expected buffer independently from the declared ranges.
        # No journal IO here. The mixed and kill proofs cover actual persistence.
        p.write_text(p.read_text().replace("pub linear struct Session {",'pub linear struct Session {\n    pub expected: str = ""').replace(
            "            let before = marks(s.place)",'''            let body=std.text.from_utf8_lossy(s.text().bytes(0,s.text().len()))
            let at=0u64
            s.expected=""
            for edit in changes {
                assert at<=edit.from && edit.from<=edit.to && edit.to<=body.len()
                s.expected.push(body[at..edit.from])
                s.expected.push(edit.text)
                at=edit.to
            }
            s.expected.push(body[at..body.len()])
            let before = marks(s.place)''').replace("    record(mut s, delta)",""))
        subprocess.run([root/"bloodw","build","app.main","--release","-o","probe"],cwd=stage,check=True)
        shutil.copy(stage/"probe",exe)
else:
    with tempfile.TemporaryDirectory(dir=root/"build") as name:
        folder=Path(name)/"session-proof"
        folder.mkdir()
        note=folder/"trial.md"
        note.write_text("start")
        script=folder/"steps"
        script.write_text(f"open {note}\nmenu 51\ntrial {int(sys.argv[1])} {int(sys.argv[2])}\n")
        subprocess.run([exe,"--headless-drive",script],check=True,
                       env=dict(os.environ,SIMPLEMD_BLOOD_HOME=name+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=str(folder)))
