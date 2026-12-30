"""A saved note goes to the Trash (or is renamed) and a different note takes its name.
One Undo must not write the old note over the different one.
The same holds for a line another program adds to the open note: Undo may take it off
the page, but the file keeps it through autosave, a quit or a kill until the user answers.
"""
from concurrent.futures import ThreadPoolExecutor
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
    note.write_bytes(b"Title\nEast\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    (root/"steps").write_bytes((f"open {note}\nmenu 51\ntype written-in-the-east-\nmenu 52\nsay\nwait-for-writer\n" + "say\n"*20 +
                              f"reader-idle\nsource-bytes Title␊West␊\nmenu UNDO\n".replace("UNDO", "54") + "reader-idle\n"*6 + "say\n").encode("utf-8"))
    with subprocess.Popen([exe, "--headless-drive", root/"steps"], env=env, stderr=subprocess.PIPE, text=True, encoding="utf-8") as child:
        out = []
        for line in child.stderr:
            out.append(line)
            if line.startswith("windows ") and not (root/".writer-done").exists():
                assert note.read_bytes() == b"written-in-the-east-Title\nEast\n"
                # A name the app does not follow, like the Trash.
                note.rename(root/"note.bak.md")
                (root/"incoming").write_bytes(b"Title\nWest\n")
                (root/"incoming").rename(note)
                (root/".writer-done").touch()
        child.wait(timeout=30)
    print("".join(out))
    assert "FAILED" not in "".join(out)
    print("different note now", note.read_bytes(), "old note", (root/"note.bak.md").read_bytes())
    assert note.read_bytes() == b"Title\nWest\n", "Undo and autosave wrote the old note over a different one"

# Another program adds a line to the open note, in the three ways programs write.
def case(way, end):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp).resolve()
        (root/"home").mkdir()
        (root/"home/config").write_text("autosave = true\n")
        note = root/"note.md"
        note.write_bytes(b"one\ntwo\nthree\nfour\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
        last = "menu 7\n" if end == "quit" else "reader-idle\n"*4 + "private-paste settled\nsay\n" + "reader-idle\n"*(200 if end == "kill" else 0)
        (root/"steps").write_text(f"open {note}\nmenu 51\ntype mine\nmenu 52\nreader-idle\nprivate-paste written\nsay\nwait-for-writer\n"
                                  + "say\n"*20 + "reader-idle\nmenu 54\n" + last)
        with subprocess.Popen([exe, "--headless-drive", root/"steps"], env=env, stderr=subprocess.PIPE, text=True) as child:
            out = []
            for line in child.stderr:
                out.append(line)
                if "copied [written" in line and not (root/".writer-done").exists():
                    assert note.read_bytes() == b"mineone\ntwo\nthree\nfour\n"
                    if way == "append":
                        with note.open("ab") as f: f.write(b"theirs\n")
                    else:
                        to = note if way == "rewrite" else root/"incoming"
                        to.write_bytes(b"mineone\ntwo\nthree\nfour\ntheirs\n")
                        if way == "replace": to.replace(note)
                    (root/".writer-done").touch()
                if end == "kill" and "copied [settled" in line: child.kill()
            child.wait(timeout=30)
        assert "FAILED" not in "".join(out), "".join(out)
        assert note.read_bytes() == b"mineone\ntwo\nthree\nfour\ntheirs\n", (way, end, "Undo took another program's line out of the file", note.read_bytes())
        # The next start shows the undone version as a question and leaves the file alone.
        (root/"again").write_text("say\n" + "reader-idle\n"*4 + "say\n")
        again = subprocess.run([exe, "--headless-drive", root/"again"], env=env, stderr=subprocess.PIPE, text=True, timeout=60)
        assert again.returncode == 0 and note.read_bytes().endswith(b"theirs\n"), (way, end, note.read_bytes(), again.stderr[-600:])
        print(way, end, "file kept", [l for l in again.stderr.splitlines() if l.startswith(("status", "windows"))][-1][:160])

with ThreadPoolExecutor(3) as pool:
    list(pool.map(lambda c: case(*c), [(way, end) for way in ("append", "rewrite", "replace") for end in ("stay", "quit", "kill")]))
