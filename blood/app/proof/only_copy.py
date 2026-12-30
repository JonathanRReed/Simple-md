"""Headless proof: a page whose file is gone gets a recovery copy, although nobody edited it.

- A kill after that brings the text back. A page whose file is there writes nothing.
- The copy goes when the file comes back with the same text, or when the user closes the page.
- A file that comes back with other text leaves the copy for the next start. A program that saves
  by deleting the file and writing it again leaves nothing behind.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
BODY = "\ufeffOnly copy 🌙\r\nof this text\n".encode()


class Case:
    def __init__(self, root, name):
        self.root = root / name
        self.guard = self.root / "guard"
        self.guard.mkdir(parents=True)
        self.env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(self.root / "home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(self.guard),
                        SIMPLEMD_BLOOD_DRAW="cpu")
        self.note = self.guard / "Gone.md"
        self.note.write_bytes(BODY)
        self.count = 0

    def drafts(self):
        return sorted((self.guard / ".drafts").glob("draft-*.smd"))

    def start(self, steps):
        self.count += 1
        script = self.root / f"steps{self.count}"
        script.write_text("\n".join(steps) + "\n", encoding="utf-8")
        return subprocess.Popen([exe, "--headless-drive", script], env=self.env, stderr=subprocess.PIPE)

    def until(self, p, ready):
        end = time.monotonic() + 10
        while not ready():
            assert p.poll() is None, (self.root.name, p.stderr.read()[-800:])
            assert time.monotonic() < end, (self.root.name, self.drafts())
            time.sleep(0.01)

    def go_on(self, stop=""):
        (self.guard / f".writer-done{stop}").touch()

    def finish(self, p):
        rc = p.wait(timeout=20)
        err = p.stderr.read().decode("utf-8", "replace")
        assert rc == 0 and "FAILED" not in err, (self.root.name, rc, err[-800:])

    def vanish(self, *after):
        """Read the note, delete its file, and wait for the copy."""
        seen, gone = self.root / "seen.png", self.root / "gone.png"
        p = self.start([f"open {self.note}", "reader-idle", f"shot {seen}", "wait-for-writer", "menu 4", "reader-idle",
                        "missing 1", f"shot {gone}", "wait-for-writer 2", *after])
        self.until(p, seen.exists)
        assert self.drafts() == [], "A page whose file is there wrote a recovery copy."
        self.note.unlink()
        self.go_on()
        self.until(p, gone.exists)
        self.until(p, lambda: len(self.drafts()) == 1)
        return p

    def comes_back(self):
        """The next start shows the text as an unsaved note, and it can be saved."""
        out = self.guard / "back.md"
        self.finish(self.start(["reader-idle", "edited 1", f"panel {out}", "menu 52", "reader-idle", "edited 0", "menu 7", "quit?"]))
        assert out.read_bytes() == BODY, out.read_bytes()
        assert self.drafts() == []


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()

    c = Case(root, "kill")
    p = c.vanish()
    p.kill()
    p.wait()
    c.comes_back()
    print("A page whose file is gone survives a kill.", flush=True)

    c = Case(root, "same")
    p = c.vanish("menu 4", "missing 0", "reader-idle")
    c.note.write_bytes(BODY)
    c.go_on("2")
    c.finish(p)
    assert c.drafts() == []

    c = Case(root, "recreate")
    p = c.vanish("menu 119", "reader-idle", "missing 0", "reader-idle")
    c.go_on("2")
    c.finish(p)
    assert c.note.read_bytes() == BODY, c.note.read_bytes()
    assert c.drafts() == []

    c = Case(root, "close")
    p = c.vanish("close-choice cancel discard", "menu 101", "reader-idle", "close-asked Could not save “Gone.md”: The file was moved or deleted. Use Save As.", "missing 1",
                 "menu 101", "reader-idle", "close-asked Could not save “Gone.md”: The file was moved or deleted. Use Save As.", "tab-count 0")
    c.go_on("2")
    c.finish(p)
    assert c.drafts() == []

    c = Case(root, "rewritten")
    p = c.vanish("menu 4", "missing 0", "reader-idle", "source-bytes Other")
    c.note.write_bytes(b"Other")
    c.go_on("2")
    c.finish(p)
    assert c.drafts() == [], "A save by another program left a recovery copy."
    print("The copy goes with the same text, a rewrite, or a close.", flush=True)

    c = Case(root, "other")
    p = c.vanish("menu 4", "missing 0", "reader-idle", "source-bytes Other")
    time.sleep(2)
    c.note.write_bytes(b"Other")
    c.go_on("2")
    c.finish(p)
    assert len(c.drafts()) == 1
    c.comes_back()
    assert c.note.read_bytes() == b"Other"
    print("A file that comes back with other text leaves the copy for the next start.", flush=True)
