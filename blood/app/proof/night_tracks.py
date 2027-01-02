"""Read the positions and colors from the post-layout frame lists."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    notes=root/"Notes"
    notes.mkdir()
    north=notes/"North.md"
    south=notes/"South.md"
    north.write_text("North")
    south.write_text("".join(f"## Port {i}\n\n"+"Coast.\n\n"*10 for i in range(30)))
    for reduce in [False,True]:
        actions=[f"open {north}",f"open {south}","size 900 600","reader-idle"]
        def clock(t):
            actions.append(f"motion-time {t}"+(" reduce" if reduce else ""))
        def trace(name,start,duration):
            for offset in (0,duration//4,duration//2,3*duration//4,duration):
                clock(start+offset)
                actions.append("motion-track "+name)
        clock(0)
        actions+=["to 12 260"]
        clock(100)
        actions+=["scroll -1400"]
        trace("rail",100,160)
        clock(400)
        actions+=["menu 34"]
        clock(650)
        actions+=["menu 37"]
        trace("color",650,140)
        actions+=["key 27 0","menu 194"]
        clock(1100)
        actions+=["menu 189","key 63232 0"]
        trace("tab",1100,160)
        clock(1400)
        actions+=["at-button Files","click","folder-section North.md|South.md","click"]
        trace("arrow",1400,150)
        steps=root/"steps"
        steps.write_text("\n".join(actions))
        home=root/str(reduce)
        home.mkdir()
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,SIMPLEMD_BLOOD_TEST_REDUCE="0",
            SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
            capture_output=True,text=True,timeout=20)
        assert not run.returncode,run.stderr[-1000:]
        for name in ("rail","color","tab","arrow"):
            values=[tuple(map(float,line.split()[2:])) for line in run.stderr.splitlines() if line.startswith("track "+name+" ")]
            assert len(values)==5,(name,values)
            print(reduce,name,values)
            gaps=[abs(value-target) for _,value,target in values]
            if reduce:
                assert not any(gaps)
            else:
                assert all(a>b for a,b in zip(gaps,gaps[1:])) and gaps[-1]==0,(name,gaps)
