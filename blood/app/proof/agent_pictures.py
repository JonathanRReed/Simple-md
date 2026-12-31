"""Run with tools/light python3 app/proof/agent_pictures.py APP [OUTDIR].
The Python process writes the change. The app stays in Read for all three shots.
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops
from drive_cases import source, wait_marker

ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT = 580, 356
BEFORE = """# Lunch on Birch Island

Meet me at the bakery at eleven. I'll pick up the sandwiches.

There's a picnic table by the cove, just past the boat ramp.

I'll bring the red blanket in case the table's taken.
"""
AFTER = (BEFORE.replace("eleven", "noon")
         .replace("There's a picnic", "Sam's coming too. He's on the 9:45 ferry.\n\nThere's a picnic")
         .replace("red blanket", "blanket"))


def pictures(exe, out, root):
    note = root/"Lunch.md"
    note.write_text(BEFORE)
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("appearance=light\nui-motion=off\n")
    (home/"state").write_text(f"window = 0 0 {WIDTH} {HEIGHT}\n")
    frames = [root/f"agent-{i}.png" for i in range(1, 4)]
    steps = root/"steps"
    steps.write_text(f"""window-size {WIDTH} {HEIGHT}
open {note}
reader-idle
in-read
{source(BEFORE)}
changes-count 0
shot {frames[0]}
wait-for-writer
reader-idle
in-read
{source(AFTER)}
changes-count 3
removal-state false false false
shot {frames[1]}
open-removal 1
removal-state true true false
shot {frames[2]}
removal-copy
say
menu 7
quit?
""")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps], env=env,
                          stderr=subprocess.PIPE, text=True) as proc:
        try:
            # Wait for the actual first frame before replacing the open file.
            wait_marker(proc, frames[0])
            staged = root/"incoming"
            staged.write_text(AFTER)
            staged.replace(note)
            (root/".writer-done").touch()
            log = proc.communicate(timeout=15)[1]
            # The removed text includes the space before "blanket".
            if proc.returncode or "copied [red ]" not in log:
                raise SystemExit(f"Could not verify the removed word. {log[-500:]}")
        finally:
            if proc.poll() is None:
                proc.kill()

    previous = None
    for frame in frames:
        with Image.open(frame) as image:
            gray = image.convert("L")
            if image.size != (2*WIDTH, 2*HEIGHT) or image.convert("RGBA").getchannel("A").getextrema()[0] != 255:
                raise SystemExit(f"{frame.name} is incomplete or the wrong size")
            low, high = gray.getextrema()
            if high-low < 100 or (previous and not ImageChops.difference(previous, gray).getbbox()):
                raise SystemExit(f"{frame.name} is blank or unchanged")
            previous = gray
    out.mkdir(parents=True, exist_ok=True)
    for frame in frames:
        (out/frame.name).write_bytes(frame.read_bytes())


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: agent_pictures.py APP [OUTDIR]")
    tmp = ROOT/"build/tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp) as folder:
        exe = Path(sys.argv[1]).resolve()
        if exe.is_dir():
            exe = exe/"Contents/MacOS/simplemd-blood"
        out = Path(sys.argv[2]) if len(sys.argv) == 3 else ROOT/"pictures"
        pictures(exe, out, Path(folder))
