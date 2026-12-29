"""Headless proof: after a crash, Save My Version writes a recovered note to its own file.

It only does so while that file is still the one in the question. A file that changed, vanished
or has a second name since then is left alone.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
KEEP = "menu 60"


class Case:
    def __init__(self, root, name, autosave, before=b"base"):
        self.root = root / f"{name}-{autosave}"
        self.guard = self.root / "guard"
        self.guard.mkdir(parents=True)
        home = self.root / "home"
        home.mkdir()
        (home / "config").write_text(f"autosave = {'true' if autosave else 'false'}\n", encoding="utf-8")
        self.env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(self.guard), SIMPLEMD_BLOOD_DRAW="cpu")
        self.note = self.guard / "Note.md"
        self.note.write_bytes(before)
        # The app dies before the words reach the file, so only the draft has them.
        ready = self.guard / "typed.png"
        with self.start(["open " + str(self.note), "reader-idle", "menu 51", "writing-select 0 0", "type mine", f"shot {ready}", "wait-for-writer"]) as p:
            self.until(p, ready)
            p.kill()
        self.note.write_bytes(before)
        assert len(self.drafts()) == 1, self.drafts()

    def drafts(self):
        return list((self.guard / ".drafts").glob("draft-*.smd"))

    def start(self, steps):
        script = self.root / "steps"
        script.write_text("\n".join(steps) + "\n", encoding="utf-8")
        (self.guard / ".writer-done").unlink(missing_ok=True)
        return subprocess.Popen([exe, "--headless-drive", script], env=self.env, stderr=subprocess.PIPE)

    def until(self, p, path):
        end = time.monotonic() + 10
        while not path.exists():
            assert p.poll() is None and time.monotonic() < end, p.stderr.read()
            time.sleep(0.01)

    def answer(self, change, *after):
        """Bring the note back, change its file while the question is open, then answer it."""
        asked = self.guard / "asked.png"
        # Not once it is there: Windows refuses while the app is still writing it.
        asked.unlink(missing_ok=True)
        with self.start(["reader-idle", "edited 1", f"shot {asked}", "wait-for-writer", KEEP, "reader-idle", *after]) as p:
            self.until(p, asked)
            change()
            (self.guard / ".writer-done").touch()
            rc = p.wait(timeout=20)
            err = p.stderr.read().decode("utf-8", "replace")
            assert rc == 0 and "FAILED" not in err, (rc, err[-800:])


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    for autosave in (False, True):
        for name, before in {"plain": b"base", "windows": b"\xef\xbb\xbfbase\r\nend"}.items():
            c = Case(root, name, autosave, before)
            c.answer(lambda: None, "edited 0", "menu 7", "quit?")
            mark = 3 if before.startswith(b"\xef") else 0
            assert c.note.read_bytes() == before[:mark] + b"mine" + before[mark:], c.note.read_bytes()
            assert c.drafts() == []

        # From then on it is an ordinary note: the next words are saved to the same file.
        c = Case(root, "next", autosave)
        c.answer(lambda: None, "edited 0", "writing-select 0 0", "type more", "menu 52", "reader-idle", "edited 0")
        assert c.note.read_bytes() == b"moreminebase", c.note.read_bytes()

        c = Case(root, "changed", autosave)
        c.answer(lambda: c.note.write_bytes(b"theirs"), "edited 1")
        assert c.note.read_bytes() == b"theirs", c.note.read_bytes()
        assert len(c.drafts()) == 1
        # The next question is about the new text, so this answer counts.
        c.answer(lambda: None, "edited 0")
        assert c.note.read_bytes() == b"minebase", c.note.read_bytes()

        c = Case(root, "gone", autosave)
        c.answer(c.note.unlink, "edited 1")
        assert not c.note.exists() and len(c.drafts()) == 1

        c = Case(root, "linked", autosave)
        os.link(c.note, c.guard / "Second.md")
        c.answer(lambda: None, "edited 1")
        assert c.note.read_bytes() == b"base" and len(c.drafts()) == 1
    print("Save My Version writes a recovered note to its own file, and never over a change it did not show.", flush=True)
