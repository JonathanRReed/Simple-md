"""Hold a successful save after publication. Expose editor status in a headless drive."""
from pathlib import Path
import hashlib
import os
import subprocess
import sys
import tempfile
import time

root = Path(__file__).resolve().parents[2]
exe = root/"build/late"
if sys.argv[1] == "build":
    app = root/"app"
    cache = Path(os.getenv("SIMPLEMD_BLOOD_ROOT", Path.home()/".t3/projects/simple-md-blood"))/"cache/alone"
    mirror = cache/hashlib.sha1(str(app).encode()).hexdigest()[:12]
    subprocess.run([app/"alone","check","app"],check=True)
    disk = mirror/"pkg/store/native"/("linux.c" if sys.platform=="linux" else "files.c")
    drive = mirror/"app/drive.blood"
    original = disk.read_text(), drive.read_text()
    assert original[0].count("    remove_folder(tmp);") == 1
    try:
        disk.write_text(original[0].replace("    remove_folder(tmp);",'''    remove_folder(tmp);
    if (!rc && getenv("HOLD")) {
        for (int i=0; i<900 && !access(getenv("HOLD"),F_OK); ++i) usleep(10000);
    }'''))
        drive.write_text(original[1].replace("        let waits = d.waits()", """        let waits = d.waits()
        if !d.panes.is_empty() && d.panes[d.driver_pane()].editor.waiting { wait = 100; waits = false }""")
                         .replace("if d.office.testing {\n        let p: view Pane", "if d.office.headless {\n        let p: view Pane"))
        subprocess.run([root/"bloodw","build","app.main","--release","-o",exe],cwd=mirror,check=True)
    finally:
        disk.write_text(original[0])
        drive.write_text(original[1])
    sys.exit()

with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    d = Path(tmp)/"session-proof"
    d.mkdir(mode=0o700)
    note = d/"note.md"
    note.write_bytes(b"base")
    hold = d/"hold"
    hold.touch()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(d/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(d), HOLD=str(hold))
    steps = d/"steps"
    steps.write_text(f"""open {note}
menu 51
type mine
menu 52
say
menu 123
menu 54
menu 4
private-paste settle
say
wait-for-writer
""" + "say\n"*12)
    with subprocess.Popen([exe,"--headless-drive",steps],env=env,stderr=subprocess.PIPE) as child:
        try:
            for line in child.stderr:
                if b"copied [settle" in line:
                    # The file is written, the answer is not here yet. Let it come.
                    assert note.read_bytes() == b"minebase"
                    hold.unlink()
                    time.sleep(1.2)
                    (d/".writer-done").touch()
                    break
            log = child.communicate(timeout=12)[1]
            assert child.returncode == 0 and not hold.exists(), log
        finally:
            if child.poll() is None:
                child.kill()
    draft = subprocess.check_output([exe,"--journal-read"],env=env,timeout=8)
    print("disk", note.read_bytes(), "draft", draft, log)
    assert note.read_bytes() == b"minebase" and draft == b"base"
    assert b"status [Saved]" not in log
    assert b"edited true" in log.splitlines()[-3], log[-700:]
