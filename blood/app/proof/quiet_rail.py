"""Check the pixels at both page edges against the headless animation clock."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    note=root/"Trip.md"
    note.write_text("".join(f"# Dock {i}\n\n"+"Read the ferry timetable.\n\n"*12 for i in range(12)))
    for reduce in (False,True):
        home=root/str(reduce)
        home.mkdir()
        (home/"config").write_text("appearance=light\nui-motion=subtle\n")
        (home/"state").write_text("window = 0 0 860 620\n")
        actions=[f"open {note}","reader-idle"]
        def frame(time,name,action=None):
            actions.append(f"motion-time {time}"+(" reduce" if reduce else ""))
            if action: actions.append(action)
            actions.append(f"shot {root}/{name}.png")
        frame(0,"rest","to 44 260")
        frame(10,"enter","to 38 260")
        frame(165,"near")
        frame(170,"leave","to 100 260")
        frame(320,"away")
        frame(360,"scroll","scroll -210")
        frame(1280,"fade")
        frame(1361,"still")
        frame(1400,"focus","key 63241 0")
        frame(1550,"focused")
        steps=root/"steps"
        steps.write_text("\n".join(actions))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
            SIMPLEMD_BLOOD_DRAW="cpu",SIMPLEMD_BLOOD_TEST_REDUCE="0"),timeout=16,capture_output=True)
        assert not run.returncode,run.stderr[-400:]
        def crop(name,side):
            with Image.open(root/(name+".png")) as im:
                assert im.size==(1720,1240)
                return im.convert("RGB").crop((0,0,44,1240) if side=="left" else (1706,54,1720,1240)).tobytes()
        rest=crop("rest","left")
        near=crop("near","left")
        assert rest!=near and rest==crop("away","left")
        assert (rest!=crop("enter","left"))==reduce
        assert crop("focused","left")!=crop("still","left")
        scroll=crop("scroll","right")
        fade=crop("fade","right")
        still=crop("still","right")
        assert scroll!=still and fade!=still and (fade==scroll)==reduce
        with Image.open(root/"still.png") as im:
            # Nothing can bleed through beside the short heading.
            assert len(im.crop((530,0,1710,46)).getcolors())==1
            assert im.getpixel((1200,47))!=im.getpixel((1200,46))
print("Heading strip, hover, focus and scroll fade passed with and without motion.")
