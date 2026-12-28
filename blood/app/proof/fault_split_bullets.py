"""An unordered list marker should not run into the split divider."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image


def margin(root, width):
    note = root/"list.md"
    note.write_text("- Steady\n- Fast")
    shot = root/f"split-{width}.png"
    subprocess.run([sys.argv[1],"--headless-render",note,shot,"--width",str(width),"--height","350",
                    "--zoom","1.6","--theme","light","--colors","3","--side"], check=True, timeout=15,
                   env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    with Image.open(shot) as page:
        scale = page.width / width
        left = page.width // 2
        # Ignore the one-pixel divider. These two rows contain no other decoration.
        ink = page.convert("L").crop((left+1, 0, page.width, page.height)).point(lambda x: 255 if x<50 else 0)
        return ink.getbbox()[0] / scale


assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    wide = margin(root, 1180)
    narrow = margin(root, 470)
    assert wide > 0, wide
    assert narrow > 0, f"List ink touches the divider at 470 pt. Wide gap {wide} pt."
