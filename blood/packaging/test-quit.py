"""Build only in a disposable Linux mirror. Substitute a ready reply and a recorder."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile

root = Path.cwd()
sys.path.insert(0,str(root/"app/proof"))
from instrument import candidate

subprocess.run(["./app/alone","check","app"],check=True)
mirror = Path(os.environ["SIMPLEMD_BLOOD_ROOT"])/"cache/alone"/hashlib.sha1(str(root/"app").encode()).hexdigest()[:12]
with candidate(mirror) as stage:
    def patch(name,old,new):
        path = stage/"app"/name
        source = path.read_text()
        assert source.count(old)==1
        path.write_text(source.replace(old,new))

    # A future configured build must still use the inert native functions.
    (stage/"app/shared/update_config.h").write_text("")
    # Allow this instrumented build's headless driver through the production
    # eligibility gate. Keep the actual command, settlement and cleanup code.
    patch("main.blood","d.office.testing = window","""d.office.testing = window
        d.office.settings.update=Update { packaged:true,signed:true,metadata:true }""")
    patch("main.blood","steps.is_none() && end.office.quitting","end.office.quitting")
    patch("updates.blood","!u.metadata || d.office.headless || d.office.testing","!u.metadata")
    patch("shared/update.h","(void)manual; return 0;","(void)manual; return 1;")
    patch("shared/update.h","sm_update_status(void) { return 0;","sm_update_status(void) { return 4;")
    patch("shared/update.h","sm_update_prompt(void) { return 0;",'sm_update_prompt(void) { return getenv("NOW")!=NULL;')
    patch("shared/update.h","(void)restart; return 0;",'fprintf(stderr,"HANDOFF %u\\n",restart); return 1;')
    exe = stage/"mock"
    subprocess.run([root/"bloodw","build","app.main","--release","-o",exe],cwd=stage,check=True)
    for now,steps,want in [
        (False,"menu 328\nsource-bytes Ferry",None),
        (False,"menu 328\nmenu 7\nquit?",0),
        (True,"menu 328\nquit?",1),
        (True,"type Go\nclose-choice cancel\nmenu 328\ntab-count 1\nsource-bytes GoFerry\ntype on\nsource-bytes GoonFerry",None),
        (True,"type Go\nclose-choice cancel\nmenu 328\ntab-count 1\nclose-choice discard\nmenu 329\nquit?",1),
        (True,"type Go\nclose-choice cancel\nmenu 328\ntab-count 1\nclose-choice discard\nmenu 7\nquit?",0),
    ]:
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            profile = base/"profile"
            profile.mkdir()
            (profile/"config").write_text("auto-update = false\nautosave = false\n")
            note = base/"route.md"
            note.write_text("Ferry")
            script = base/"steps"
            script.write_text("menu 51\n"+steps+"\n")
            env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(base))
            env.pop("NOW",None)
            if now: env["NOW"]="1"
            run = subprocess.run([exe,"--headless-drive",script,note],env=env,capture_output=True,text=True,timeout=15)
            assert run.returncode==0,(steps,run.stderr)
            calls = [line for line in run.stderr.splitlines() if line.startswith("HANDOFF ")]
            assert calls==([] if want is None else [f"HANDOFF {want}"]),(steps,calls)
            assert note.read_bytes()==b"Ferry"
    print("Later, restart, cancelled close, continued typing, retry and ordinary quit passed.")
