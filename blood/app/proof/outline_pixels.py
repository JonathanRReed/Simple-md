"""The selected outline row follows the passage when the document scrolls."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp).resolve()
    (root/".git").mkdir()
    note=root/"A %?#.md"
    note.write_text("# First\n\n"+"Start.\n\n"*50+"## Second\n\n"+"Finish.\n\n"*50)
    for theme in ["light","dark"]:
        home=root/theme
        home.mkdir()
        (home/"config").write_text(f"appearance={theme}\nui-motion=off\n")
        first,second=[home/f"{i}.png" for i in range(2)]
        steps=root/"steps"
        steps.write_text("\n".join([f"open {note}","size 900 640","menu 44","review 1","menu 34",
            "menu 197","clipboard-is A%20%25%3F%23.md#first","to 600 300","click","at First",
            f"shot {first}","to 600 300","scroll -50000","off-page First","at Finish",f"shot {second}"]))
        run=subprocess.run([sys.argv[1],"--headless-drive",steps],env=dict(os.environ,
            SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"),
            timeout=12,capture_output=True,text=True)
        assert not run.returncode,run.stderr[-500:]
        def rows(path):
            image=Image.open(path).convert("RGB")
            scale=image.width/900
            return tuple(image.getpixel((int(160*scale),int(y*scale))) for y in (96,128,160))
        a,b=rows(first),rows(second)
        assert a[0]==b[1]!=a[1]==b[0]==a[2]==b[2],(a,b)
