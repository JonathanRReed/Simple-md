"""Mac, 2x display, Pillow. Run only while idle, from blood/:
IDLE_ONLY=1 tools/when-free python3 app/proof/window_picture.py APP OUTDIR
APP can be the release bundle or its executable. Writes light.png and dark.png.
"""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw

WIDTH, HEIGHT = 1180, 760
FERRY = """# Saturday on Birch Island

Meet me by the ticket office at **8:15**. If we miss the first ferry, we'll have time for coffee at the bakery.

## Ferry times

| Crossing | North Pier | Birch Island |
| :--- | ---: | ---: |
| First boat | 8:30 | 8:55 |
| Next boat | 9:45 | 10:10 |

- [x] Book two tickets
- [ ] Pick up lunch at the bakery
"""
WALK = """# The lighthouse walk

Take the **coast path** to the lighthouse.
The old road is shorter on the way back.

```mermaid
flowchart LR
  Pier --> Cove --> Lighthouse
  Lighthouse --> Pier
```

## Before we leave

- [x] Download the map
- [ ] Fill both water bottles
"""


def drive(exe, root):
    profile = root/"profile"
    profile.mkdir()
    ferry, walk = root/"Ferry times.md", root/"Lighthouse walk.md"
    ferry.write_text(FERRY)
    walk.write_text(WALK)
    # frame-picture inserts the preceding shot above the document layer,
    # below the native controls. AppKit then draws the window into a bitmap.
    # Move the caret off the heading so Live Preview hides the Markdown.
    steps = root/"steps"
    steps.write_text(f"""appearance light
open {ferry}
open {walk}
resize {{{WIDTH}, {HEIGHT}}}
tabs windows 1
tabs count 2
menu 24
menu 108
tabs ax 0
shown {ferry}
menu 20
menu 20
menu 59
reader-idle
at coffee
click
key 63235 1
to 0 0
reader-idle
live-rendered
drawn-block Saturday
drawn-block Pick up lunch
shot {root}/light.png.page.png
frame-picture {root}/light.png
appearance dark
menu 109
tabs ax 1
shown {walk}
menu 25
menu 21
menu 84
reader-idle
divider 50
drawn-block lighthouse
drawn-block water bottles
shot {root}/dark.png.page.png
frame-picture {root}/dark.png
cmd q
quit?
""")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    try:
        result = subprocess.run([exe, "--window-drive", steps], cwd=root, env=env,
                                capture_output=True, text=True, timeout=40)
    except subprocess.TimeoutExpired:
        raise SystemExit("Window pictures timed out after 40 seconds. The app was stopped.") from None
    if result.returncode:
        raise SystemExit(f"Window pictures failed (exit {result.returncode}). {result.stderr[-800:]}")


def check(frame, page, theme):
    w, h = frame.size
    if frame.size != (2*WIDTH, 2*HEIGHT) or page.size != frame.size:
        raise SystemExit(f"{theme}: expected a 2x window on a Retina display, got {frame.size} and {page.size}")
    # The two images should agree on the page, even after color conversion.
    # Check both halves so a missing source or preview also fails.
    gray = frame.convert("L")
    diff = ImageChops.difference(gray, page.convert("L"))
    for left, right in ((32, w//2-8), (w//2+8, w-32)):
        region = (left, 108, right, h-32)
        pixels = gray.crop(region).histogram()
        ink = sum(pixels[:120] if theme == "light" else pixels[135:])
        if ink < 5000 or ink > sum(pixels)//2 or frame.getchannel("A").crop(region).getextrema()[0] < 250:
            raise SystemExit(f"{theme}: empty, transparent or wrong-theme document")
        if sum(diff.crop(region).histogram()[32:]) > ink//10:
            raise SystemExit(f"{theme}: window does not contain the rendered page")
    # Only the full frame has the traffic lights, tab labels and mode buttons.
    for left, right, name in ((12, 156, "window buttons"), (170, w//2, "tabs"), (w//2, w-20, "toolbar")):
        if sum(diff.crop((left, 4, right, 80)).histogram()[24:]) < 80:
            raise SystemExit(f"{theme}: missing {name}")


def rounded(frame):
    # AppKit caches a rectangle. Keep every interior pixel and antialias
    # only the four corners that the window server normally clips.
    mask = Image.new("L", frame.size, 255)
    corner = Image.new("L", (128, 128))
    ImageDraw.Draw(corner).ellipse((0, 0, 255, 255), fill=255)
    corner = corner.resize((32, 32), Image.Resampling.LANCZOS)
    for xy in ((0, 0), (0, frame.height-32), (frame.width-32, frame.height-32), (frame.width-32, 0)):
        mask.paste(corner, xy)
        corner = corner.transpose(Image.Transpose.ROTATE_90)
    frame.putalpha(ImageChops.darker(frame.getchannel("A"), mask))
    return frame


def pictures(exe, out, root):
    drive(exe, root)
    for theme in ("light", "dark"):
        path = root/f"{theme}.png"
        with Image.open(path) as image, Image.open(str(path)+".page.png") as page:
            frame = image.convert("RGBA")
            check(frame, page, theme)
        rounded(frame).save(path, dpi=(144, 144))
    out.mkdir(parents=True, exist_ok=True)
    for theme in ("light", "dark"):
        path = out/f"{theme}.png"
        path.write_bytes((root/path.name).read_bytes())
        print(path)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: window_picture.py APP OUTDIR")
    exe = Path(sys.argv[1]).resolve()
    if exe.is_dir():
        exe = exe/"Contents/MacOS/simplemd-blood"
    if not exe.is_file() or (exe.parent.parent/"PlugIns").exists():
        raise SystemExit("Expected the release app without Finder extensions.")
    tmp = Path(__file__).resolve().parents[2]/"build/tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(dir=tmp) as folder:
            pictures(exe, Path(sys.argv[2]), Path(folder))
    except OSError as exc:
        raise SystemExit(f"Could not make window pictures. {exc}") from None
