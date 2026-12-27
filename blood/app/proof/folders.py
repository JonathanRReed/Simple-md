"""Exercise the last file, keyboard wrap, Finder order and a live directory edit."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/".home"))
    folder = root/"notes"
    folder.mkdir()
    for n in range(1,10001):
        (folder/f"Trail {n}.md").touch()
    last = folder/"Trail 10000.md"
    last.write_text("# Last")
    for i in (1,9998,9999):
        (folder/f"Trail {i}.md").write_text("# Note")
    tail = "|".join(f"Trail {i}.md" for i in range(9701,10001))
    steps = root/"steps"
    steps.write_text(f"""open {last}
cmd B
choices {tail}|Open Quickly…
type 10000
choices Trail 10000.md
cmd B
invoke 181
front-file Trail 10000.md
notice-is That’s the end of this list.
tabs count 1
invoke 182
front-file Trail 9999.md
menu 30
front-file Trail 10000.md
menu 31
front-file Trail 9999.md
menu 35
type 999
type 8
choices Trail 9998.md
key 13 0
front-file Trail 9998.md
cmd q
quit?
""")
    if subprocess.run([sys.argv[1],"--window-drive",steps],env=env,timeout=25).returncode:
        sys.exit(1)
    a = root/"A.md"
    a.write_text("# Home")
    (root/"B.md").symlink_to(a)
    ready = root/"ready.png"
    steps.write_text(f"""open {a}
menu 37
choices A.md|B.md|notes
shot {ready}
pause
pause
pause
choices A.md|C.md|notes
to 92 160
click
front-file C.md
cmd q
quit?
""")
    with subprocess.Popen([sys.argv[1],"--window-drive",steps],env=env) as app:
        end = time.monotonic()+8
        while not ready.exists() and app.poll() is None and time.monotonic()<end:
            time.sleep(.005)
        assert ready.exists()
        (root/"B.md").unlink()
        (root/"C.md").write_text("# New")
        (root/".D.md").touch()
        assert app.wait(timeout=10)==0
    # A plain text document is visible to Open but absent from the Markdown list.
    middle = root/"B.txt"
    middle.write_text("Plain text")
    steps.write_text(f"""open {middle}
invoke 181
front-file C.md
open {middle}
invoke 182
front-file A.md
menu 35
type newnote
choices
key 27 0
shot {root}/scanned.png
pause
pause
menu 35
type newnote
choices NewNote.md
key 13 0
front-file NewNote.md
cmd q
quit?
""")
    with subprocess.Popen([sys.argv[1],"--window-drive",steps],env=env) as app:
        end = time.monotonic()+8
        while not (root/"scanned.png").exists() and app.poll() is None and time.monotonic()<end:
            time.sleep(.005)
        assert (root/"scanned.png").exists()
        (root/"NewNote.md").write_text("# Fresh")
        if app.wait(timeout=20):
            sys.exit(1)
