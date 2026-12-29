"""Keep the decoded local image while editing its address, then show a missing file on blur."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from drive_cases import source

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    image = Path(__file__).resolve().parents[2]/"spikes/page/moon.png"
    shutil.copy(image, root/"one.png")
    shutil.copy(image.with_name("wave.svg"), root/"two.svg")
    raw = "Intro.\n\n![alt](one.png)\n\nAfter paragraph.\n\nEnd"
    final = raw.replace("alt", "alts").replace("one.png", "xtwo.svg")
    note = root/"image.md"
    note.write_bytes(raw.encode("utf-8"))
    steps = root/"steps"
    actions = [f"open {note}", "menu 59", "reader-idle", "steady-image one.png alt",
        "writing-select 11 11", "image-source ![alt](one.png)", "steady-image one.png alt",
        "writing-select 13 13", "type s", "steady-image one.png alts", "writing-select 16 23",
        "type tw.svg", "writing-select 18 18", "reader-idle", "steady-image one.png alts", "image-source ![alts](tw.svg)",
        "pending-image o one.png", "reader-idle", "steady-image two.svg alts", "writing-select 0 0", "image-source",
        "steady-image two.svg alts", "writing-select 16 16", "type x", "steady-image two.svg alts",
        "writing-select 0 0", "no-image", source(final)]
    steps.write_text("\n".join(actions))
    (root/"profile").mkdir()
    (root/"profile/config").write_text("autosave = false\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    run = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env, capture_output=True,
                         text=True, timeout=15)
    assert run.returncode==0, run.stderr
    assert note.read_text()==raw
print("Image edit and paragraph position passed")
