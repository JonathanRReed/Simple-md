"""A saved note goes to the Trash (or is renamed) and a different note takes its name.
One Undo must not write the old note over the different one.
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
    (root/"home/config").write_text("autosave = true\n")
    note = root/"note.md"
    note.write_text("Title\nEast\n", encoding="utf-8", newline="\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    (root/"steps").write_text(f"open {note}\nmenu 51\ntype written-in-the-east-\nmenu 52\nsay\nwait-for-writer\nsay\n"
                              f"source-bytes Title␊West␊\nmenu UNDO\n".replace("UNDO", "54") + "reader-idle\n"*6 + "say\n",
                              encoding="utf-8", newline="\n")
    with subprocess.Popen([exe, "--headless-drive", root/"steps"], env=env, stderr=subprocess.PIPE, text=True, encoding="utf-8") as child:
        out = []
        for line in child.stderr:
            out.append(line)
            if line.startswith("windows ") and not (root/".writer-done").exists():
                assert note.read_bytes() == b"written-in-the-east-Title\nEast\n"
                # A name the app does not follow, like the Trash.
                note.rename(root/"note.bak.md")
                (root/"incoming").write_text("Title\nWest\n", encoding="utf-8", newline="\n")
                (root/"incoming").rename(note)
                (root/".writer-done").touch()
        child.wait(timeout=30)
    print("".join(out))
    assert "FAILED" not in "".join(out)
    print("different note now", note.read_bytes(), "old note", (root/"note.bak.md").read_bytes())
    assert note.read_bytes() == b"Title\nWest\n", "Undo and autosave wrote the old note over a different one"
