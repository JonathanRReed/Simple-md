"""Another program saves the note in the moment before Edit is chosen. The editor opens on the new text.

Usage: edit_while_saved.py APP. Headless, disposable folders only.
"""
import concurrent.futures
import os
from pathlib import Path
import subprocess
import sys
import tempfile

exe = Path(sys.argv[1]).resolve()
NEW = "title\n\nfrom the other program\n\nend\n"


def enter(mode):
    name, tag = mode
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp).resolve()/"session-proof"
        (root/"home").mkdir(parents=True, mode=0o700)
        (root/"home/config").write_text("autosave = false\n")
        note, steps = root/"note.md", root/"steps"
        note.write_text("title\n\nend\n")
        steps.write_text(f"open {note}\nsay\nhold-for-writer\nmenu {tag}\ntype mine\nmenu 52\nreader-idle\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
        run = subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE, text=True)
        log = ""
        for line in run.stderr:
            log += line
            if line.startswith("windows "):
                (root/"new.tmp").write_text(NEW)
                os.replace(root/"new.tmp", note)
                (root/".writer-done").touch()
                break
        log += run.stderr.read()
        assert run.wait(30) == 0, log[-600:]
        text = note.read_text()
        assert text.replace("mine", "") == NEW and text.count("mine") == 1, (name, text, log[-600:])


with concurrent.futures.ThreadPoolExecutor(4) as pool: list(pool.map(enter, (("edit", 50), ("source", 51), ("live", 59), ("side", 84))))
print("Edit opens although the note was saved elsewhere a moment before, and both texts are in the file")
