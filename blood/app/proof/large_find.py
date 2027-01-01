"""Use tools/proofs APP large_find.py. Keep every note inside a private home."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory(dir=root/"build") as tmp:
    folder = Path(tmp)
    note = folder/"book.md"
    paragraph = b"visible "+b"The log rested beside the water. "*30+b"\n\n"
    size = 10*1024*1024
    raw = b"stop1 "+(paragraph*(size//len(paragraph)+1))[:size-12]+b" stop2"
    assert len(raw)==size
    note.write_bytes(raw)
    steps = folder/"steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(folder/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=tmp)
    steps.write_text(f"""open {note}
menu 51
menu 71
cancel-search visible
cancel-search water
literal stop
matches 2 matches
pattern stop([0-9])
matches 2 matches
replace-all found$1
reader-idle
recount-complete
matches 0 matches
scan-budget
menu 79
cmd s
state
close
""")
    # The budget is the slowest single step by the clock. Another program can stretch one step, not all three tries.
    for left in (2, 1, 0):
        note.write_bytes(raw)
        # A try that ends early leaves unsaved text, and the app rightly brings it back.
        shutil.rmtree(folder/".drafts", ignore_errors=True)
        result = subprocess.run([sys.argv[1],"--window-drive",steps],env=env,text=True,capture_output=True,timeout=10)
        log = f"load {os.getloadavg()}\n"+result.stdout+result.stderr
        (root/"build"/("large-find-"+os.environ.get("SIMPLEMD_BLOOD_DRAW","default")+".log")).write_text(log)
        if not result.returncode: break
        print(log, file=sys.stderr)
        if not left or "peak search step" not in log or "FAILED" in log: sys.exit(result.returncode)
    assert note.read_bytes()==raw.replace(b"stop",b"found")
