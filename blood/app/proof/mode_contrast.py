"""Compare the selected segment with just the extra outline omitted."""
from pathlib import Path
import os
import subprocess
import tempfile
from PIL import Image,ImageChops

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as temp:
    folder=Path(temp)
    toolbar=folder/"toolbar"
    subprocess.run(["clang","-fobjc-arc","-framework","Cocoa",Path(__file__).with_name("night_toolbar.m"),
                    "-o",toolbar],check=True)
    subprocess.run([toolbar,folder],check=True,timeout=10)
    for theme in ("light","dark"):
        def render(name):
            return Image.open(folder/f"detached-900-{name}-{theme}.png").convert("RGB")
        delta=ImageChops.difference(render("contrast"),render("omitted")).convert("L")
        bounds=delta.getbbox()
        assert bounds,(theme,"no outline")
        x,y,right,bottom=bounds
        assert right-x>40 and bottom-y>20 and right<delta.width//2,bounds
        assert not delta.crop((x+12,y+12,right-12,bottom-12)).getbbox()
        print(theme,bounds)
