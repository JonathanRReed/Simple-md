"""A wider sidebar must not reveal letters that already fit. Notices belong over the page."""
from pathlib import Path
from PIL import Image, ImageChops
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve() / "session-proof"
    folder = root / "Trip"
    folder.mkdir(parents=True)
    names = ["Equipment", "Crossings", "Lights", "Packing list"]
    files = [folder / (name+".md") for name in names]
    for file in files:
        file.write_text("# Ferry\n\nMeet at the pier.")
    errors = []
    for theme in ("light", "dark"):
        profile = root / theme
        profile.mkdir()
        (profile/"config").write_text(f"ui-motion=off\nappearance={theme}\nautosave=false\n")
        (profile/"state").write_text("window = 0 0 860 450\n")
        steps = root / "steps"
        actions = [*(f"open {file}" for file in files), "menu 194", "sidebar 180",
                   f"shot {profile}/normal.png", "resize-tabs 300", f"shot {profile}/wide.png",
                   "resize-tabs 180", "menu 39", "notice-is Tab pinned", f"shot {profile}/pin.png"]
        steps.write_text("\n".join(actions))
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
        result = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env, timeout=18,
                                capture_output=True, text=True)
        assert result.returncode == 0, result.stderr[-500:]
        def image(name):
            frame = Image.open(profile/(name+".png")).convert("RGB")
            assert frame.size == (1720,900)
            return frame
        title = (32,160,231,224)
        if ImageChops.difference(image("normal").crop(title), image("wide").crop(title)).getbbox():
            errors.append(theme+" clipped name")
        pin = image("pin")
        # The page below this short note is blank except for the notice.
        if pin.getpixel((392,854)) == pin.getpixel((600,854)):
            errors.append(theme+" hidden notice")
    assert not errors, errors
    print("Sidebar names and pin notices passed in both appearances")
