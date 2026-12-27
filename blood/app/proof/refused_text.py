"""Text the editor refuses must not shift where the next words land.

Usage: refused_text.py APP
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
    root = Path(tmp).resolve()
    (root/"home").mkdir()
    (root/"home/config").write_text("autosave = false\n")
    note = root/"note.md"
    note.write_text("alpha beta\n")
    (root/"steps").write_text(f"open {note}\nmenu 51\nclient-insert X\nreader-idle\nclient-insert bad␀text\nreader-idle\nsay\n"
                              "source-bytes Xalpha␠beta␊\nclient-insert Y\nreader-idle\nsource-bytes XYalpha␠beta␊\nmenu 52\nreader-idle\nreader-idle\nsay\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    done = subprocess.run([exe, "--headless-drive", root/"steps"], env=env, stderr=subprocess.PIPE, text=True, timeout=40)
    print(done.returncode, done.stderr)
    assert done.returncode == 0 and "FAILED" not in done.stderr
    assert "Input retained" in done.stderr, "the refusal is not shown"
    assert note.read_bytes() == b"XYalpha beta\n", note.read_bytes()
