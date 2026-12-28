"""Run the instrumented app offscreen, repeatedly returning to the same note."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
seconds=int(sys.argv[2])
cycles=int(sys.argv[3])
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    notes=[]
    for i in range(31):
        note=root/f"note{i}.md"
        note.write_text((f"# Dock{i}\n\nThe cabin stands beside the lake. "+"North of town. "*12+"\n\n")*100)
        notes.append(note)
    def close(n):
        return ["menu 101"]*n
    def check(n):
        return ["scroll 1000000","at Dock0",f"mark {n}"]
    def visit(count):
        return [f"open {p}" for p in notes[1:30]]+["switches "+str(count)]+close(29)
    def churn(count):
        return [f"open {notes[-1]}\nat Dock30\nmenu 101\nat Dock0"]*count
    # Include caches for all files, the size of the tab bar and the scroll range at both ends.
    steps=[f"open {notes[0]}"]+visit(60)+churn(10)+["sweep 2"]+check(200)
    for i in range(int(os.getenv("REPEAT","1"))-1):
        steps+=visit(2000)+check(300+2*i)+churn(cycles)+check(301+2*i)
    steps+=visit(2000)+check(201)
    steps+=churn(cycles)+check(202)+[f"sweep {seconds}"]+check(203)
    path=root/"steps"
    path.write_text("\n".join(steps))
    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/profile",SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
             SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([sys.argv[1],"--headless-drive",path],env=env,stderr=subprocess.PIPE,text=True) as p:
        for line in p.stderr:
            print(line.rstrip(),os.getloadavg()[0],flush=True)
        assert p.wait()==0
