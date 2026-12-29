"""Copy paths without using the system clipboard. Exercise the review lock in the same tab."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp)
    (root/"repo/.git").mkdir(parents=True)
    (root/"repo/notes").mkdir()
    path = root/"repo/notes/Night sky.md"
    raw = b"\xef\xbb\xbf# Note\r\n\r\n- [ ] test\r\n"
    path.write_bytes(raw)
    outside = root/"outside.md"
    outside.write_text("elsewhere")
    env = dict(os.environ,SIMPLEMD_BLOOD_EDIT_ONLY=tmp,SIMPLEMD_BLOOD_HOME=tmp+"/home")
    steps = root/"steps"
    blocked = [12,50,51,52,53,54,55,57,59,60,61,62,67,68,69,71,72,73,74,75,77,78,84,99,119,120,*range(130,169)]
    steps.write_text(f"""open {outside}
menu 118
say
open {path}
menu 117
say
menu 118
say
menu 44
open {path}
"""+"".join(f"menu {tag}\nsay\n" for tag in blocked)+"""menu 44
say
menu 7
quit?
""")
    run = subprocess.run([exe,"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=40)
    output = run.stderr
    assert run.returncode == 0, output
    assert f"copied [{path}]" in output and f"copied [{path.relative_to(root/'repo')}]" in output, output
    assert "outside a Git repository" in output
    assert output.count("review locked true") == len(blocked), output
    assert output.count("Unlock review to edit this file.") == len(blocked)
    assert path.read_bytes() == raw and not list((root/".drafts").glob("draft-*"))
    print("Absolute, relative and non-repository paths, relayed open and",len(blocked),"locked commands passed")
