"""Sample frames from the real drawing path at a fixed clock, including Reduce Motion."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    notes=[root/f"Day {i}.md" for i in range(6)]
    body="# North\n\n- [ ] Bring a coat\n\nWalk to the ferry."
    for file in notes:
        file.write_bytes(body.encode("utf-8"))
    for which in ("subtle","off","reduce","system"):
        profile=root/which
        profile.mkdir()
        (profile/"config").write_text("autosave=false\nui-motion="+("off" if which=="off" else "subtle")+"\n")
        (profile/"state").write_text("".join(f"recent = 0 0 {file}\n" for file in notes))
        steps=root/"steps"
        actions=[]
        def clock(t, force=False):
            actions.append(f"motion-time {t}"+(" reduce" if force or which=="reduce" else ""))
        def sample(name, start, duration):
            for t in [0,duration//4,duration//2,3*duration//4,duration]:
                clock(start+t)
                actions.append("motion-frame "+name)
                if name=="split" and t==50:
                    # The clock stays frozen until the keystroke and undo land.
                    original=body.replace(" ","␠").replace("\n","␊")
                    actions.extend(["writing-select 0 0","type Q","source-bytes Q"+original,
                                    "menu 54","source-bytes "+original])
        clock(0)
        actions+=["info-has Open Quickly…","welcome-action quick","click"]
        sample("open",0,120)
        clock(200)
        actions+=["key 27 0"]
        sample("close",200,100)
        actions+=[f"open {notes[0]}"]
        clock(400)
        actions+=["menu 34"]
        sample("side",400,200)
        actions+=["menu 34"]
        clock(800)
        actions+=["menu 84"]
        sample("split",800,200)
        actions+=["writing-select 0 0","type x"]
        clock(1010,True)
        actions+=["source-bytes x"+body.replace(" ","␠").replace("\n","␊"),"menu 54",
                  "source-bytes "+body.replace(" ","␠").replace("\n","␊")]
        steps.write_text("\n".join(actions))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu",
            SIMPLEMD_BLOOD_TEST_REDUCE="1" if which=="system" else "0"),
            capture_output=True,text=True,timeout=22)
        assert not run.returncode,(which,run.stderr[-1000:])
        for name in ("open","close","side","split"):
            frames=[tuple(map(int,line.split()[2:4])) for line in run.stderr.splitlines() if line.startswith("motion "+name+" ")]
            print(which,name,frames)
            assert len(frames)==5
            alpha=[a for _,a in frames]
            if which!="subtle":
                assert alpha==[0 if name=="close" else 255]*5
            elif name=="close":
                assert alpha[0]==255 and alpha[-1]==0 and all(a>b for a,b in zip(alpha,alpha[1:]))
            else:
                assert alpha[0]==128 and alpha[-1]==255 and all(a<b for a,b in zip(alpha,alpha[1:]))
        assert all(file.read_text()==body for file in notes)
