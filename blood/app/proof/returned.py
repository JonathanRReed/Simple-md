"""Change the hidden note, then put back its original bytes. Its local edit must survive."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp)
    note = root/"note.md"
    note.write_text("base")
    (root/"second.md").write_text("second")
    (root/"home").mkdir()
    (root/"home/config").write_text("autosave = false\n")
    env = dict(os.environ,SIMPLEMD_BLOOD_EDIT_ONLY=tmp,SIMPLEMD_BLOOD_HOME=str(root/"home"))
    steps = root/"steps"
    steps.write_text(f"""open {note}
menu 51
type x
open {root}/second.md
say
say
say
open {note}
menu 52
say
open {root}/second.md
say
say
say
open {note}
menu 52
menu 7
quit?
""")
    with subprocess.Popen([exe,"--headless-drive",steps],stderr=subprocess.PIPE,text=True,env=env) as app:
        try:
            phase = 0
            log = []
            for line in app.stderr:
                log.append(line)
                if phase == 0 and "file second.md" in line:
                    note.write_text("other")
                    phase = 1
                if phase == 1 and "Choose which version" in line:
                    note.write_text("base")
                    phase = 2
            assert app.wait(timeout=6)==0 and phase==2,log
            assert note.read_bytes()==b"xbase" and not list((root/".drafts").glob("*.smd"))
        finally:
            if app.poll() is None:
                app.kill()
    print("Restoring the original clears the hidden conflict and keeps the local edit")
