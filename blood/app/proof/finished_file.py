"""Run through tools/proofs. Round trip the finished drag URLs on a private board."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Pier.md"
    note.write_text('---\ntitle: "Ferry / West: *?<>|...  "\n---\n\nFirst version')
    long = root/"Long.md"
    long.write_text("# "+"😀"*61+"\n\nSecond version")
    empty = root/"Dots.md"
    empty.write_text("# ...\n\nThird version")
    dest = root/"taken.html"
    dest.write_text("winner")
    steps = root/"steps"
    steps.write_text(f"""open {note}
panel {root}/export.html
menu 47
panel {root}/export.pdf
menu 46
approved-panel {dest}
menu 47
state
open {long}
menu 47
open {empty}
menu 47
cmd q
quit?
""")
    env = dict(os.environ,TMPDIR=str(root),SIMPLEMD_BLOOD_HOME=str(root/"home"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    result = subprocess.run([sys.argv[1],"--window-drive",steps],env=env,timeout=15,capture_output=True,text=True)
    assert result.returncode==0,result.stderr[-700:]
    files = [Path(s[10:].removesuffix(" in "+str(root))).resolve() for s in result.stderr.splitlines() if s.startswith("prepared: ")]
    assert len(files)==5,result.stderr[-700:]
    assert all(f.parent.parent==root for f in files),files
    assert [f.name for f in files]==["Ferry _ West_ _____."+ext for ext in ("html","pdf","html")]+["😀"*60+".html","Untitled.html"],files
    for i,ext in enumerate(("html","pdf")):
        assert files[i].read_bytes()==(root/("export."+ext)).read_bytes()
    assert "First version" in files[0].read_text() and "Second version" in files[3].read_text()
    assert "Third version" in files[4].read_text()
    assert "File already exists. Choose a new name. / Try Again / Cancel" in result.stderr
    assert dest.read_text()=="winner"
    steps.write_text(f"open {note}\nmenu 47\nexpire-copy\ncmd q\nquit?\n")
    result = subprocess.run([sys.argv[1],"--window-drive",steps],env=env,timeout=15,capture_output=True,text=True)
    assert result.returncode==0,result.stderr[-700:]
