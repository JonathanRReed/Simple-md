"""Compare completed offscreen frames from both renderers, including a Display P3 PNG."""
from pathlib import Path
from PIL import Image
import numpy as np
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe=Path(sys.argv[1]).resolve()
dest=Path("build/pictures")
dest.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    pix=np.zeros((1440,2560,4),dtype=np.uint8)
    pix[:,:,0]=np.arange(2560)//10
    pix[:,:,1]=np.arange(1440)[:,None]//6
    pix[:,:,2]=180
    pix[:,:,3]=np.arange(2560)//10
    pix[::60,:,3]=255
    icc=Path("/System/Library/ColorSync/Profiles/Display P3.icc").read_bytes()
    Image.fromarray(pix).save(root/"lake.png",icc_profile=icc)
    note=root/"page.md"
    note.write_text(("# Lake\n\n![Lake](lake.png)\n\n"+
        "~~~swift\nlet docks = [1,2,3]\n~~~\n\n|East|West|\n|---|---|\n|Oak|Pine|\n\n"+
        "~~~mermaid\nflowchart LR\n A[Oak] --> B[Pine]\n~~~\n\n")*10)
    other=root/"side.md"
    other.write_text(Path("app/proof/first.md").read_text())
    fails=[]
    for w,h,z in [(2560,1440,2),(3008,1692,2),(6016,3384,1),(768,640,2)]:
        for theme in ("light","dark"):
            for i,opts in enumerate([[],["--beside",str(other),"--zoom","1.5","--scroll","742"],
                                     ["--zoom","0.75","--scroll","1381","--side"]]):
                label=f"{w}-{z}-{theme}-{i}"
                frames=[]
                for draw in ("cpu","metal"):
                    env=dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp+"/profile",SIMPLEMD_BLOOD_DRAW=draw)
                    if z==1: env["SMD_1X"]="1"
                    if draw=="cpu": env["SMD_CHECK_PAINT"]="1"
                    png=dest/f"{label}-{draw}.png"
                    run=subprocess.run([exe,"--headless-render",note,png,"--width",str(w),"--height",str(h),
                                        "--theme",theme,*opts],env=env,capture_output=True,text=True)
                    assert not run.returncode,(label,run.stderr[-400:])
                    assert ("metal device" in run.stderr)==(draw=="metal"),run.stderr
                    with Image.open(png) as im:
                        assert im.size==(w*z,h*z),im.size
                        frames.append(np.asarray(im.convert("RGBA")))
                worst=bad=0
                for y in range(0,h*z,128):
                    diff=np.abs(frames[0][y:y+128].astype(np.int16)-frames[1][y:y+128]).max(axis=2)
                    worst=max(worst,int(diff.max()))
                    bad+=np.count_nonzero(diff>2)
                print(label,worst,bad,flush=True)
                if bad: fails.append(label)
    assert not fails,fails
