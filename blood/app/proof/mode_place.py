"""Headless, generated prose. Compare the actual top source line and insertion point."""
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

rng = random.Random(99417)
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()/"session-proof"
    root.mkdir()
    note = root/"Walk.md"
    note.write_text("".join(f"## Stop {i}\n\n"+"A short walk by the **lake**. "*rng.randint(1,12)+"\n\n" for i in range(120)))
    steps = [f"open {note}", "menu 51"]
    for i in range(40):
        steps += [f"size {rng.randrange(560,1150)} 760",f"scroll {-rng.randrange(60,400)}",
                  f"to 170 {rng.randrange(90,290)}","click","mode-place"]
        for tag in ([59,50,51] if i%2 else [50,59,51]):
            steps += [f"menu {tag}", "mode-place"]
    (root/"steps").write_text("\n".join(steps))
    result = subprocess.run([sys.argv[1],"--headless-drive",root/"steps"],text=True,capture_output=True,timeout=80,
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    assert not result.returncode, result.stderr[-1000:]
    rows=[tuple(map(int,s.split()[1:])) for s in result.stderr.splitlines() if s.startswith("mode-place ")]
    assert len(rows)==160
    bad=[]
    for j in range(0,len(rows),4):
        start=rows[j]
        if rows[j+3][2]!=start[2] or any(abs(r[0]-start[0])>1 or r[3]!=start[3] for r in rows[j+1:j+4]):
            bad.append((j//4,rows[j:j+4]))
    print("120 transitions, failures",len(bad),bad[:5])
    assert not bad
