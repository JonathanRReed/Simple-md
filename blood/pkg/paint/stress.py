"""Queue with the instrumented release binary. All windows are offscreen."""
from pathlib import Path
from PIL import Image
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()/"session-proof"
    root.mkdir()
    picture=Image.linear_gradient("L").resize((2560,1440))
    photo=Image.new("RGBA",picture.size,(225,45,25,255))
    photo.putalpha(picture)
    photo.save(root/"dock.png",icc_profile=Path("/System/Library/ColorSync/Profiles/Display P3.icc").read_bytes())
    notes=[]
    for i in range(100):
        file=root/f"note{i}.md"
        file.write_text((f"# Dock{i}\n\n![Sky](dock.png)\n\n~~~swift\nlet tree = 1\n~~~\n\n"
                         "| Road | Length |\n|---|---|\n| Oak | 12 |\n\n"
                         "~~~mermaid\nflowchart LR\n A[Oak] --> B[Pine]\n~~~\n\n")*(50 if i<2 else 1))
        notes.append(file)
    for w,h in [(2560,1440),(3008,1692),(900,820)]:
        for draw in (["cpu","metal"] if w!=3008 else ["metal","cpu"]):
            profile=root/f"{draw}-{w}"
            profile.mkdir()
            (profile/"state").write_text(f"window = 0 0 {w} {h}\n")
            (profile/"config").write_text("appearance="+("dark" if w==3008 else "light")+"\n")
            steps=root/"steps"
            actions=[f"open {notes[0]}","reader-idle","at Dock0","mark 10"]
            if w==900:
                actions.extend(f"open {path}\nat Dock{i}" for i,path in enumerate(notes[1:],1))
                actions+=["host-count 1","menu 194","menu 194","menu 103","at Dock98","menu 102","at Dock99"]
            else:
                actions+=["sweep 2","mark 11","menu 20","menu 21",f"open {notes[1]}","menu 92",
                          f"focused-reader {notes[1]}","menu 194","menu 194","menu 108","reader-idle"]
            actions+=["mark 12",f"shot {profile}/last.png"]
            steps.write_text("\n".join(actions))
            env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                     SIMPLEMD_BLOOD_DRAW=draw)
            if w==900: env["SMD_CHECK_PAINT"]="1"
            run=subprocess.run([exe,"--headless-drive",steps],env=env,capture_output=True,text=True,timeout=60)
            print(draw,w,os.getloadavg()[0],run.stderr[-1000:],flush=True)
            assert run.returncode==0
            with Image.open(profile/"last.png") as im: assert im.size==(w*2,h*2),im.size
