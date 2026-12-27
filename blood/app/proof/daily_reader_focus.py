"""Check the focus outline on all four sides of the actual rendered reading area."""
from pathlib import Path
from PIL import Image
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp).resolve()
    home=root/"profile"
    home.mkdir()
    note=root/"Reader.md"
    note.write_text("The pier is open.\n")
    out=Path(os.environ.get("READING_PICTURES",root))
    out.mkdir(exist_ok=True,parents=True)
    actions=[f"open {note}"]
    for mode in (51,59,84):
        actions.extend(["menu 24" if mode==51 else "menu 25",f"shot {out}/idle{mode}.png",f"menu {mode}",
                        "menu 187", "in-read",f"shot {out}/ring{mode}.png", "to 300 255", "click",
                        f"shot {out}/blur{mode}.png"])
    steps=root/"steps"
    steps.write_text("\n".join(actions))
    subprocess.run([sys.argv[1],"--headless-drive",steps],check=True,timeout=20,env=dict(os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root),SIMPLEMD_BLOOD_DRAW="cpu"))
    for mode in (51,59,84):
        idle,ring,blur=(Image.open(out/f"{label}{mode}.png").convert("RGB") for label in ("idle","ring","blur"))
        w,h=ring.size
        for x,y in [(1,h//2),(w-2,h//2),(w//2,1),(w//2,h-2)]:
            paper=idle.getpixel((x,y))
            assert paper==blur.getpixel((x,y)),(mode,x,y)
            assert max(abs(a-b) for a,b in zip(paper,ring.getpixel((x,y))))>=24,(mode,x,y,paper,ring.getpixel((x,y)))
        assert ring.getpixel((8,h//2))==idle.getpixel((8,h//2))
print("Read command shows the focus outline, pointer interaction clears it")
