"""Interrupt recovery twice. Only the successor journal should survive."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp)/"session-proof"
    root.mkdir(mode=0o700)
    profile = root/"settings"
    profile.mkdir()
    (profile/"config").write_text("autosave = false\n")
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    drafts = root/".drafts"
    steps = root/"steps"

    def kill(script):
        steps.write_text(script+"\n"+"say\n"*300)
        with subprocess.Popen([exe,"--headless-drive",steps],env=env,stderr=subprocess.PIPE) as child:
            try:
                for line in child.stderr:
                    if line.startswith(b"windows "):
                        child.kill()
                        want = 1 if sys.platform == "win32" else -signal.SIGKILL
                        assert child.wait(timeout=5) == want
                        return
                raise AssertionError((child.wait(),script))
            finally:
                if child.poll() is None:
                    child.kill()

    def recovered():
        assert len(list(drafts.glob("draft-*.smd")))==1,list(drafts.iterdir())
        return subprocess.check_output([exe,"--journal-read"],env=env,timeout=6)

    path = root/"note.md"
    path.write_text("base")
    kill(f"open {path}\nmenu 51\ntype first")
    assert recovered() == b"firstbase",recovered()
    path.unlink()
    kill("type second")
    assert recovered() == b"secondfirstbase",recovered()
    with next(drafts.glob("draft-*.smd")).open("ab") as log:
        log.write(b"torn")
    kill("type third")
    assert recovered()==b"thirdsecondfirstbase",recovered()
    assert not path.exists()
    assert len(list(drafts.glob("*.damaged")))==1
    damaged = drafts/"draft-damaged.smd"
    damaged.write_bytes(b"broken")
    damaged.chmod(0o600)
    steps.write_text("say\n")
    out = subprocess.run([exe,"--headless-drive",steps],env=env,timeout=8,capture_output=True,check=True)
    assert b"windows 2 " in out.stderr,out.stderr
    assert damaged.read_bytes()==b"broken"
    print("Recovered edits after repeated kills, a missing source, a torn tail and a damaged header")

with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp)/"session-proof"
    root.mkdir(mode=0o700)
    drafts = root/".drafts"
    steps = root/"steps"
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    for name in ["east","west"]:
        (root/name).mkdir()
        (root/name/"same.md").write_text(name)
    kill(f"open {root}/east/same.md\nmenu 51\ntype A\nopen {root}/west/same.md\nmenu 51\ntype B")
    steps.write_text("say\n")
    child = subprocess.run([exe,"--headless-drive",steps],env=env,capture_output=True,timeout=8,check=True)
    assert b"windows 2 " in child.stderr,child.stderr
    (root/"log").mkdir(mode=0o700,exist_ok=True)
    bodies = []
    for log in drafts.glob("draft-*.smd"):
        selected = root/"log"/log.name
        log.rename(selected)
        bodies.append(subprocess.check_output([exe,"--journal-read"],env=env,timeout=6))
        selected.unlink()
    assert sorted(bodies) == [b"Aeast",b"Bwest"],bodies
    print("Same-named documents recovered independently")
