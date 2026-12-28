"""An unordered list marker should not run into the split divider."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image


def margin(root, width, theme):
    note = root/"list.md"
    note.write_text("- Steady\n- Fast")
    shot = root/f"split-{theme}-{width}.png"
    subprocess.run([sys.argv[1],"--headless-render",note,shot,"--width",str(width),"--height","350",
                    "--zoom","1.6","--theme",theme,"--colors","3","--side"], check=True, timeout=15,
                   env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(root/"profile"),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
    with Image.open(shot) as page:
        scale = page.width / width
        left = page.width // 2
        # Ignore the one-pixel divider. These two rows contain no other decoration.
        ink = page.convert("L").crop((left+1, 0, page.width, page.height)).point(lambda x: 255 if (x<50 if theme=="light" else x>205) else 0)
        left = ink.getbbox()[0]
        # A missing bullet would leave an even wider margin. Each dot must
        # occupy an isolated strip before the first letter of its row.
        end = left
        while ink.crop((end,0,end+1,ink.height)).getbbox():
            end += 1
        assert 7 <= (end-left)/scale <= 13, (width,theme,left,end)
        dots = ink.crop((left,0,end,ink.height))
        bands = [y for y in range(dots.height) if dots.crop((0,y,dots.width,y+1)).getbbox()]
        assert sum(b-a>1 for a,b in zip(bands,bands[1:]))==1, (width,theme,bands)
        return left / scale


assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    for theme in ("light","dark"):
        wide = margin(root, 1180, theme)
        narrow = margin(root, 470, theme)
        assert wide > 0, wide
        assert narrow > 0, f"List ink touches the divider at 470 pt. Wide gap {wide} pt."
