"""Use tools/proofs with an instrumented executable on macOS 14 or later."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    note=root/"page.md"
    note.write_text("# Moon\n\nThe tide is out.")
    steps=root/"steps"
    steps.write_text(f"open {note}\nmenu 51\nkey 124 0\nkey 123 0\nrequest-ticks\ncmd q\nquit?")
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/profile",SIMPLEMD_BLOOD_EDIT_ONLY=tmp,LINK_PROOF="1")
    p=subprocess.run([sys.argv[1],"--window-drive",steps],env=env,capture_output=True,text=True,timeout=12)
    (Path(sys.argv[1]).parent/(Path(sys.argv[1]).name+"-controls.txt")).write_text(p.stderr)
    assert not p.returncode,p.stderr[-900:]
    ticks=[line for line in p.stderr.splitlines() if line.startswith("tick ")]
    assignments=[line.split()[1:] for line in p.stderr.splitlines() if line.startswith("assign ")]
    if env.get("SIMPLEMD_BLOOD_DRAW")!="metal":
        assert "srgb 1" in p.stderr and "srgb 0" not in p.stderr,p.stderr[-500:]
    assert ticks[0]=="tick 0 0 0",ticks
    i=ticks.index("tick 1 1 1")
    assert ticks[i+1]=="tick 0 1 0",ticks
    assert assignments and all(a!=b for a,b in assignments),assignments
    assert note.read_text()=="# Moon\n\nThe tide is out."
