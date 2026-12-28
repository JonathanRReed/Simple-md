"""Check Enchant's US suggestions, an emoji offset, replacement and Undo."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    home=root/"profile"
    home.mkdir()
    (home/"config").write_text("autosave=false\nspellcheck=true\n")
    note=root/"Spelling.md"
    note.write_text("🌙 helloo pier.")
    steps=root/"steps"
    steps.write_text(f"open {note}\nmenu 51\nreader-idle\nspelling-pass\nsource-at 6\nspelling-choices\n"
                     "menu 204\nsource-bytes 🌙␠hello␠pier.\nmenu 54\nsource-bytes 🌙␠helloo␠pier.")
    env=dict(os.environ,HOME=tmp,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=tmp,
             LANGUAGE="en_US",LANG="C.UTF-8")
    subprocess.run([sys.argv[1],"--headless-drive",steps],env=env,timeout=12,check=True)
    assert note.read_text()=="🌙 helloo pier."
    print("US suggestions, correction and Undo after an emoji passed.")
