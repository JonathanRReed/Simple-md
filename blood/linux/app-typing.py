"""Time XTest key dispatch through the first changed text pixels in private Xvfb."""
import os
from pathlib import Path
import statistics
import subprocess as sp
import sys
import tempfile
import time

from PIL import Image, ImageChops
from Xlib import X, display
from Xlib.ext import xtest

assert sys.platform=="linux" and os.getenv("SIMPLEMD_XVFB")=="1"
exe=Path(sys.argv[1]).resolve()
server=display.Display()
key=server.keysym_to_keycode(ord("x"))
print("load",os.getloadavg(),flush=True)

def pixels():
    data=window.get_image(0,85*scale,210*scale,60*scale,X.ZPixmap,0xffffffff).data
    return Image.frombytes("RGB",(210*scale,60*scale),data,"raw","BGRX").getchannel("R")

for scale in (1,2):
    samples=[]
    for trial in range(3):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"Ferry.md"
            path.write_text("# Departures\n\n"+"\n\n".join(f"## Day {i}\n\nBoard at the pier." for i in range(80)))
            profile=Path(tmp)/"settings"
            profile.mkdir()
            env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(profile),SIMPLEMD_BLOOD_SCALE=str(scale))
            proc=sp.Popen([exe,path],env=env)
            try:
                wid=sp.check_output(["xdotool","search","--sync","--onlyvisible","--name","Departures"],
                                    timeout=12,text=True).splitlines()[0]
                window=server.create_resource_object("window",int(wid))
                sp.run(["xdotool","windowfocus",wid,"key","ctrl+t"],check=True,timeout=5)
                time.sleep(.55)
                for i in range(10):
                    before=pixels()
                    start=time.perf_counter_ns()
                    xtest.fake_input(server,X.KeyPress,key)
                    xtest.fake_input(server,X.KeyRelease,key)
                    server.flush()
                    while True:
                        after=pixels()
                        end=time.perf_counter_ns()
                        # A caret blink alone must not count as the new letter.
                        box=ImageChops.difference(before,after).getbbox()
                        if box and box[2]-box[0]>=5*scale:
                            samples.append(round((end-start)/1e6,3))
                            break
                        assert end-start<3_000_000_000,(scale,trial,i,box)
                    time.sleep(.06)
                sp.run(["xdotool","key","ctrl+a","ctrl+c"],check=True,timeout=5)
                time.sleep(.2)
                assert sp.check_output(["xclip","-selection","clipboard","-o"],timeout=5)==b"x"*10
            finally:
                proc.terminate()
                proc.wait(timeout=8)
    print(scale,"x",len(samples),"typing ms median",statistics.median(samples),"p95",sorted(samples)[28],samples,flush=True)
print("load",os.getloadavg())
