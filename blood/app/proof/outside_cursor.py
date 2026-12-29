"""Headless proof: another program changes the note under the user's cursor, selection or half-typed word.

What the user types next goes where they were, never into the other program's lines.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
OLD = "one two\nmiddle\nother33x\n"


def run(root, name, old, first, theirs, then):
    """Do the first steps, let the other program save, then do the rest."""
    box = root / name
    (box / "home").mkdir(parents=True)
    (box / "home/config").write_text("autosave = false\n", encoding="utf-8")
    note, ready, script = box / "note.md", box / "ready.png", box / "steps"
    note.write_bytes(old.encode())
    steps = [f"open {note}", "menu 51", "reader-idle", *first, f"shot {ready}", "wait-for-writer", "reader-idle", "reader-idle", *then]
    script.write_text("\n".join(steps) + "\n", encoding="utf-8")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(box / "home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(box), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE) as p:
        end = time.monotonic() + 15
        while not ready.exists():
            assert p.poll() is None and time.monotonic() < end, p.stderr.read()
            time.sleep(0.01)
        note.write_bytes(theirs.encode())
        (box / ".writer-done").touch()
        rc = p.wait(timeout=30)
        err = p.stderr.read().decode("utf-8", "replace")
    assert rc == 0 and "FAILED" not in err, (name, rc, err[-800:])
    return note.read_bytes().decode()


save = ["menu 52", "reader-idle", "edited 0"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    theirs = "one\nmiddle\nother33x\nother34x\n"
    got = run(root, "cursor", OLD, ["writing-select 7 7"], theirs, ["type mine", *save])
    assert got == "onemine\nmiddle\nother33x\nother34x\n", got

    # The other program adds lines before, inside and after what is selected.
    theirs = "zero\none two\nmiddle\nnew\nother33x\nother34x\n"
    got = run(root, "selection", OLD, ["writing-select 4 17"], theirs, ["type mine", *save])
    assert got == "zero\none mineher33x\nother34x\n", got

    # Half a word is still being composed. It stays, and lands where it was begun.
    theirs = "zero\none two\nmiddle\nother33x\nother34x\n"
    got = run(root, "composing", OLD, ["writing-select 4 4", "ime-mark かな"], theirs, ["preedit-is かな", "ime-commit 仮名", "reader-idle", "reader-idle", *save])
    assert got == "zero\none 仮名two\nmiddle\nother33x\nother34x\n", got
print("Typing, a selection and a half-typed word keep their place when another program changes the note.", flush=True)
