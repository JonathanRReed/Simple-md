"""Stall a staged replacement before publication in a disposable test build."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from instrument import candidate

assert os.environ["MAC_SLOT_HELD"]
root = Path(__file__).resolve().parents[2]
app = root/"app"
if sys.argv[1]=="build":
    subprocess.run([app/"alone","check","app"],check=True)
    cache = Path(os.environ.get("SIMPLEMD_BLOOD_ROOT",Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
    with candidate(cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]) as stage:
        p = stage/"pkg/store/native/files.c"
        code = p.read_text().replace("int smd_flush(int fd) {",'''int smd_flush(int fd) {
    char name[PATH_MAX];
    if (getenv("WAITING") && !fcntl(fd,F_GETPATH,name) && strstr(name,"simplemd-conflict-")) {
        fprintf(stderr,"waiting for release\\n");
        for (int i=0; i<800 && access(getenv("WAITING"),F_OK)==0; ++i) usleep(10000);
    }''')
        assert "waiting for release" in code
        p.write_text(code)
        # Advance the script once the actual slow-save status is visible.
        p = stage/"app/drive.blood"
        p.write_text(p.read_text().replace("        let waits = d.waits()",'''        let waits = d.waits()
        if !d.panes.is_empty() && d.panes[d.driver_pane()].editor.waiting { wait = 100; waits = false }'''))
        subprocess.run([root/"bloodw","build","app.main","--release","-o",root/"build/stall"],cwd=stage,check=True)
else:
    with tempfile.TemporaryDirectory(dir=root/"build") as tmp:
        note = Path(tmp)/"note.md"
        note.write_text("base")
        hold = Path(tmp)/"hold"
        hold.touch()
        steps = Path(tmp)/"steps"
        steps.write_text(f"""open {note}
menu 51
commit x
cmd s
state
cmd q
menu 123
commit y
editor-value xybase
state
pause
pause
panel {tmp}/copy.md
menu 53
cmd q
quit?
""")
        env = dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=tmp,WAITING=str(hold))
        with subprocess.Popen([sys.argv[1],"--window-drive",steps],env=env,text=True,stderr=subprocess.PIPE) as child:
            try:
                output = []
                for line in child.stderr:
                    output.append(line)
                    if "Stopped waiting." in line: hold.unlink(missing_ok=True)
                    if "FAILED " in line: hold.unlink(missing_ok=True)
                assert child.wait(timeout=15)==0,repr("".join(output))
            finally:
                if child.poll() is None: child.kill()
        assert "waiting for release" in "".join(output)
        assert not hold.exists() and note.read_bytes()==b"base"
        assert (Path(tmp)/"copy.md").read_bytes()==b"xybase"
