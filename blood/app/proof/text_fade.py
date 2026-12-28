"""Sample the letters themselves. A fading background can hide fully opaque text."""
from pathlib import Path
from PIL import Image, ImageChops
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
errors = []
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()/"session-proof"
    root.mkdir()
    note = root/"Harbor.md"
    note.write_text("# West gate")
    for mode in ("light","dark"):
        frames = {}
        for draw in ("cpu","metal"):
            home = root/f"{mode}-{draw}"
            home.mkdir()
            (home/"config").write_text(f"appearance={mode}\nautosave=false\nui-motion=subtle\n")
            (home/"state").write_text("window = 0 0 680 460\n")
            steps = root/"steps"
            actions = [f"open {note}", "reader-idle"]
            def sample(name, start, duration, action):
                actions.extend([f"motion-time {start}",action])
                for i in range(5):
                    actions.extend([f"motion-time {start+i*duration//4}", f"shot {home}/{name}-{i}.png"])
            sample("sidebar",0,200,"menu 194")
            actions.extend(["menu 194","motion-time 500","menu 36"])
            sample("palette",600,100,"key 27 0")
            sample("split",800,200,"menu 84")
            steps.write_text("\n".join(actions))
            env = dict(os.environ, SIMPLEMD_BLOOD_TEST_REDUCE="0", SIMPLEMD_BLOOD_DRAW=draw,
                       SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_HOME=str(home))
            run = subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=20)
            assert not run.returncode, run.stderr[-500:]
            # Open Tabs, Settings and the preview heading. No page text behind the palette sample.
            for name,box in [("sidebar",(24,16,202,68)),("palette",(308,300,504,356)),("split",(694,40,1290,200))]:
                levels = []
                for i in range(5):
                    pixels = Image.open(home/f"{name}-{i}.png").convert("RGB").crop(box)
                    if draw=="cpu":
                        frames[name,i]=pixels
                    else:
                        delta=ImageChops.difference(pixels,frames[name,i])
                        if any(hi>2 for _,hi in delta.getextrema()):
                            errors.append((mode,name,i,delta.getextrema()))
                    lo,hi=pixels.convert("L").getextrema()
                    levels.append(hi-lo)
                print(mode,draw,name,levels)
                if name=="palette":
                    if levels[2]>=levels[0]//2:
                        errors.append((mode,draw,"palette still opaque",levels.copy()))
                    levels.reverse()
                if levels[-1]<80 or levels[-1]-levels[0]<30 or any(a>b+1 for a,b in zip(levels,levels[1:])):
                    errors.append((mode,draw,name,levels))
assert not errors, errors
