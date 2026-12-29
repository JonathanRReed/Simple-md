"""Use headless events to pause, resume and stop following an open file."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    note = Path(tmp)/"log.md"
    note.write_text("".join(f"Passage {i}\n\n" for i in range(300)))
    steps = Path(tmp)/"steps"
    steps.write_text(f"""open {note}
size 420 480
menu 44
to 40 460
click 1
review 1
size 900 650
menu 43
say
scroll 350
say
scroll -10000
say
scroll 350
to 164 635
click 1
say
to 164 635
click 1
say
to 62 635
click 1
say
menu 7
quit?
""")
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    run = subprocess.run([exe,"--headless-drive",steps],capture_output=True,text=True,env=env,timeout=12)
    log = run.stderr
    assert run.returncode == 0,log
    rows = re.findall(r"review locked true following (\w+) changed false tail ([0-9.]+)",log)
    assert [row[0] for row in rows]==["true","false","true","true","false"],log
    assert float(rows[1][1]) > 2 and all(float(rows[i][1])<2 for i in (0,2,3,4)),log
    print("Tail pauses above the bottom, resumes on return, and both footer buttons work")
