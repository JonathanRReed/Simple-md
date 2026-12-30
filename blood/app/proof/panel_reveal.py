"""A panel that opens shows nothing ahead of its moving edge: no divider, no code box, no words."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
kept=Path("build/windows-proofs").resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"Harbor.md"
    body="# Harbor\n\nThe ferry leaves at noon.\n\n```js\nlet boats = 3\n```\n\n> Bring a coat.\n\n| a | b |\n| - | - |\n| 1 | 2 |\n\n"*4
    note.write_text(body)
    steps=root/"steps"
    # Command, time and the part of the window that the open panel ends or starts at.
    for name,tag in (("split",84),("side",34)):
        moving,done=root/(name+"-50.png"),root/(name+"-300.png")
        steps.write_text(f"open {note}\nreader-idle\nmotion-time 500\nmotion-time 1000\nmenu {tag}\n"
                         f"motion-time 1050\nshot {moving}\nmotion-time 1300\nshot {done}\n")
        env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"home"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                 SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_BLOOD_TEST_REDUCE="0")
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,timeout=20,capture_output=True,text=True)
        assert not run.returncode,run.stderr[-500:]
        a,b=(Image.open(p).convert("RGB") for p in (moving,done))
        if kept.is_dir(): a.save(kept/f"reveal-{name}.png")
        w,h=a.size
        scale=w/860
        left=1-(1-50/200)**3
        if name=="split":
            # The source keeps the left half. The edge comes in from the right.
            start,edge=w//2-int(2*scale),int(w-(w/2)*left)-int(3*scale)
        else:
            # The page moved at once. The panel uncovers its 244 points from the left.
            start,edge=int(244*left*scale)+int(3*scale),int(243*scale)
        gap=a.crop((start,int(40*scale),edge,h-int(40*scale)))
        assert edge-start>40*scale,(name,start,edge)
        colors=gap.getcolors(1<<20)
        assert len(colors)==1,(name,start,edge,sorted(colors,reverse=True)[:4])
        full=b.crop((start,int(40*scale),edge,h-int(40*scale)))
        assert len(full.getcolors(1<<20))>10,name
        # The finished page has its words. Without this an empty page passes everything above.
        words=b.crop((int(260*scale),int(60*scale),w-int(20*scale),h-int(40*scale))).convert("L")
        # Letters are the smaller side, on a light page and on a dark one.
        levels=words.histogram()
        ink=min(sum(levels[:110]),sum(levels[146:]))
        print("ink",name,round(ink/scale**2))
        assert ink>800*scale**2,(name,ink)
        assert note.read_text()==body
        print("ok",name,gap.size)
