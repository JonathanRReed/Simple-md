"""Check the welcome screen and Open Quickly against the same generated history."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    profile = root / "profile"
    profile.mkdir()
    names = ["a.md", "b.txt", "c.MDX", "d.markdown", "e.mkd", "f.mdown", "g.md"]
    files = []
    for index, name in enumerate(names):
        path = root / f"Folder{index}" / name
        path.parent.mkdir()
        path.write_text("Test")
        files.append(path)
    (profile / "state").write_text("".join(f"recent = 0 0 {path}\n" for path in files))
    steps = root / "steps"
    steps.write_text("\n".join([
        "welcome a.md|c.MDX|d.markdown|e.mkd|f.mdown",
        *[f"info-has Folder{i}" for i in [0, 2, 3, 4, 5]], "info-lacks Folder1", "info-lacks Folder6",
        "menu 35", "picker-row a.md", "picker-row g.md", "key 27 0", "menu 6", "welcome",
        "menu 35", "choices", "key 27 0", "info-has Drop a Markdown file",
    ]))
    subprocess.run([sys.argv[1], "--headless-drive", steps], check=True, timeout=12,
        env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)))
