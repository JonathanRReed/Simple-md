"""Exercise menu dispatch and the private AppKit text client with a suspended editor."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
tags = [12,50,51,52,53,54,55,57,59,60,61,*range(62,70),71,72,73,74,75,77,78,84,99,119,120,*range(130,169)]
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp)
    path = root/"lock.md"
    path.write_text("safe")
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/home",SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    steps = root/"steps"
    steps.write_text(f"""open {path}
menu 51
commit draft
cmd z
editor-value safe
menu 50
invoke 44
state
locked-routes
cmd P
type Unlock Tab
choices Unlock Tab
key 27 0
at safe
click 2
stroke 0 a
mark に
commit moved
cmd v
cmd z
cmd b
cmd s
drop {path}
finder {path}
"""+"".join(f"menu {tag}\n" for tag in tags)+f"""state
invoke 44
menu 51
editor-value safe
menu 50
invoke 44
close
cmd n
open {path}
menu 51
editor-value safe
cmd q
quit?
""")
    result = subprocess.run([exe,"--window-drive",steps],env=env,timeout=12,capture_output=True,text=True)
    assert result.returncode==0,repr(result.stderr)
    assert result.stderr.count("review locked true")==2,result.stderr
    assert path.read_bytes()==b"safe" and not list((root/".drafts").glob("*.smd"))
    print(len(tags),"commands, text input, shortcuts, drop, relay, service request and unlock passed")
