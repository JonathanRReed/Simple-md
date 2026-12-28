"""Compare a shared renderer with a fresh full-size atlas for each page."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"settings"))
    notes = [
        "A warm start with a few letters.",
        "".join(chr(0x4e00+i) for i in range(520)),
        "".join(chr(0x1f300+i) for i in range(250)),
        "A warm start with a few letters.",
    ]
    steps = ["size 900 820", "menu 24"]
    for i, note in enumerate(notes):
        src = root/f"{i}.md"
        src.write_text(note)
        subprocess.run([sys.argv[1], "--headless-render", src, root/f"fresh{i}.png",
                        "--height", "820", "--theme", "light"], env=env, check=True)
        steps.extend([f"open {src}", f"shot {root}/shared{i}.png"])
    (root/"steps").write_text("\n".join(steps))
    subprocess.run([sys.argv[1], "--headless-drive", root/"steps"], env=env, check=True)
    for i in range(len(notes)):
        # A window starts its page 16 points below the headless render.
        fresh, shared = root/f"fresh{i}-page.png", root/f"shared{i}-page.png"
        subprocess.run(["magick", root/f"fresh{i}.png", "-gravity", "south", "-chop", "0x32", "+repage", fresh], check=True)
        subprocess.run(["magick", root/f"shared{i}.png", "-gravity", "north", "-chop", "0x32", "+repage", shared], check=True)
        subprocess.run(["magick", "compare", "-metric", "AE", fresh, shared, "null:"], check=True)
    print("Shared atlas frames match four fresh renders")
