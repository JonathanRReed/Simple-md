"""Crop real sidebar pixels at 2x with a strip of the adjacent page for comparison."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image,ImageDraw,ImageFont
from frame_step import profile,NOTE

assert os.environ["MAC_SLOT_HELD"]
exe,out=[Path(arg).resolve() for arg in sys.argv[1:3]]
sheet=Image.new("RGB",(4*544,2*714),"#808080")
draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc",22)
with tempfile.TemporaryDirectory() as tmp:
    for col,name in enumerate(("Editorial","GitHub","Solarized","Contrast")):
        for row,mode in enumerate(("light","dark")):
            root=Path(tmp)/f"{name}-{mode}"
            root.mkdir()
            env=profile(root,bool(row),1084,704)
            with (root/"home/config").open("a") as f:
                f.write(f"sidebar-width=244\ntheme-{mode}={name.lower()}-{mode}\n")
            files=[root/(title+".md") for title in ("Stations","Charts","AGENTS")]
            for f in files: f.write_text(NOTE)
            shot=root/"sidebar.png"
            steps=root/"steps"
            steps.write_text("\n".join([*(f"open {f}" for f in files),"reader-idle","menu 334","sidebar 244","reader-idle",
                          "selected-control AGENTS.md","at-button Headings","to 360 80",f"shot {shot}"])+"\n")
            subprocess.run([exe,"--headless-drive",steps],env=env,check=True,timeout=15,capture_output=True)
            with Image.open(shot) as im:
                assert im.size==(2168,1408)
                x,y=544*col,714*row
                draw.text((x+16,y+10),f"{name} {mode}",font=font,fill="white")
                sheet.paste(im.crop((0,0,540,660)),(x,y+46))
                assert im.getpixel((12,48))!=im.getpixel((380,238)),(name,mode)
sheet.save(out/"themes.png")
