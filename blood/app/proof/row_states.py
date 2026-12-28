"""The pointer, keyboard target and open document can be on three different rows."""
from pathlib import Path
from PIL import Image, ImageChops
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
errors = []
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()/"session-proof"
    folder = root/"Harbor"
    folder.mkdir(parents=True)
    notes = [folder/(name+".md") for name in ("Packing list", "Pier map", "Sunday crossing")]
    for note in notes:
        note.write_text("# "+note.stem+"\n\n## Landing\n\n## Crossing")
    for mode in ("light", "dark"):
        for high in (False, True):
            home = root/f"{mode}-{high}"
            home.mkdir()
            (home/"config").write_text(f"appearance={mode}\nautosave=false\n")
            (home/"state").write_text("window = 0 0 860 500\n")
            env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                       SIMPLEMD_BLOOD_TEST_REDUCE="1", SIMPLEMD_BLOOD_DRAW="cpu")
            if high:
                env["SIMPLEMD_BLOOD_TEST_CONTRAST"] = "1"
            def shot(name):
                return f"shot {home}/{name}.png"
            steps = root/"steps"
            steps.write_text("\n".join([*(f"open {p}" for p in notes), "menu 194", "sidebar 180",
                "folder-section Packing list.md|Pier map.md|Sunday crossing.md", shot("current"),
                "resize-tabs 300", shot("wide-current"), "key 63233 0", shot("wide"),
                "resize-tabs 180", "to 400 340", shot("key"),
                "to 60 128", shot("over"), "to 400 340", shot("leave"), "to 60 232", shot("folder"),
                "key 13 0", "at Packing", "grab-tab 0", shot("down"), "release-tab 0", shot("up"),
                "menu 194", "menu 36", shot("palette"), "to 300 172", shot("command"),
                "key 13 0", "at Packing", "menu 37", "choices Packing list.md|Pier map.md|Sunday crossing.md",
                shot("files"), "to 60 128", shot("file"), "to 400 340", "menu 34", shot("outline"), "to 60 160", shot("heading")]))
            run = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env, timeout=20,
                                 capture_output=True, text=True)
            assert not run.returncode, run.stderr[-500:]
            def image(name):
                return Image.open(home/f"{name}.png").convert("RGB")
            def check(ok, what):
                if not ok:
                    errors.append((mode, high, what))
            frame = image("over")
            assert frame.size == (1720, 1000)
            # The folder already has a heading. Sunday crossing.md fits at either width.
            name = (34,290,316,350)
            check(image("key").crop(name).tobytes()==image("wide").crop(name).tobytes(), "clipped filename")
            check(image("current").crop(name).tobytes()==image("wide-current").crop(name).tobytes(), "clipped focused name")
            # The open file also appears below the folder heading, after an icon.
            folder_name = (60,560,342,624)
            check(frame.crop(folder_name).tobytes()==image("wide").crop(folder_name).tobytes(), "clipped folder name")
            icon = (24, 16, 56, 48)
            def mark(y):
                x,top,right,bottom = icon
                return frame.crop((x,2*y+top,right,2*y+bottom)).tobytes()
            check(mark(216)==mark(248) and mark(280)!=mark(248), "no distinct open file mark")
            # Sample just inside the left edge, clear of all text.
            check(len({frame.getpixel((26, 2*y)) for y in (96,128,160,182)}) >= 3, "ambiguous rows")
            check(frame.getpixel((26,192)) != frame.getpixel((26,320)), "focus looks selected")
            check(frame.getpixel((16,192)) != frame.getpixel((8,192)), "missing focus ring")
            check(len(set(frame.crop((346,160,356,224)).getdata()))==1, "extra bar beside focus ring")
            for a, b, y in [("key","over",112), ("key","folder",216), ("down","up",80),
                            ("palette","command",155), ("files","file",112), ("outline","heading",144)]:
                changed = ImageChops.difference(image(a),image(b)).getbbox()
                check(changed and 2*y <= changed[1] < changed[3] <= 2*(y+32), (a,b,changed))
            left = (0,0,360,1000)
            check(image("key").crop(left).tobytes()==image("leave").crop(left).tobytes(), "stale hover")
assert not errors, errors
print("Sidebar, folder, palette and outline row states passed in light, dark and increased contrast")
