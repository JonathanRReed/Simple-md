"""Headless proof: another program reads a note, the user types and the app saves, and then that
program writes its older text back over the user's words.

- One Undo brings back exactly those words, wherever the cursor is, while typing or reading, and
  after several saves. Nothing is saved until the user answers, and Save My Version puts the words
  in the file.
- Without an Undo the words come back at the next start, after a quit and after a kill. The file
  keeps the other program's text until the user answers, and either answer settles it.
- A program that read the words and changed something else leaves no draft behind.
"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
UNDO, KEEP, ACCEPT, SAVE, SOURCE, READ, LIVE, QUIT = (f"menu {n}" for n in (54, 60, 61, 52, 51, 50, 59, 7))
OLD = "# Plan\n\nfirst line\n\nlast line\n"
MINE = "# Plan\n\nMy own words.first line\n\nlast line\n"
TYPED = ["writing-select 8 8", "type My own words.", SAVE, "reader-idle", "edited 0"]
SHOWN = ["reader-idle", "reader-idle"]


def page(text):
    return "source-bytes " + text.replace("\n", "␊")


class Note:
    def __init__(self, root, name, body=OLD):
        self.root = root / name
        self.guard = self.root / "guard"
        self.guard.mkdir(parents=True)
        self.note = self.guard / "Plan.md"
        self.note.write_bytes(body.encode())
        self.count = 0

    def text(self):
        return self.note.read_bytes().decode()

    def drafts(self):
        return len(list((self.guard / ".drafts").glob("draft-*.smd")))

    def run(self, steps, writes=(), kill=False):
        """Drive the app. At each wait, write the next text the way an agent does: in place."""
        self.count += 1
        script = self.root / f"steps{self.count}"
        shots = [self.root / f"ready{self.count}-{i}.png" for i in range(len(writes) + kill)]
        lines, i = [], 0
        for step in steps + (["WAIT"] if kill else []):
            if step == "WAIT":
                lines += [f"shot {shots[i]}", f"wait-for-writer {self.count}-{i}", *SHOWN]
                i += 1
            else:
                lines.append(step)
        script.write_text("\n".join(lines) + "\n", encoding="utf-8")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(self.root / "home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(self.guard),
                   SIMPLEMD_BLOOD_DRAW="cpu")
        p = subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE)
        for i, shot in enumerate(shots):
            end = time.monotonic() + 15
            while not shot.exists():
                assert p.poll() is None, (self.root.name, p.stderr.read()[-800:])
                assert time.monotonic() < end, self.root.name
                time.sleep(0.01)
            if i == len(writes):
                p.kill()
                p.wait()
                return
            before, after = writes[i]
            assert self.text() == before, (self.root.name, self.text())
            self.note.write_bytes(after.encode())
            (self.guard / f".writer-done{self.count}-{i}").touch()
        err = p.stderr.read().decode("utf-8", "replace")
        assert p.wait(timeout=20) == 0 and "FAILED" not in err, (self.root.name, err[-800:])


def undone(root, name, more=(), saved=MINE, theirs=OLD, then=()):
    n = Note(root, name)
    n.run([f"open {n.note}", SOURCE, "reader-idle", *TYPED, *more, "WAIT", page(theirs), "edited 0",
           *then, UNDO, page(saved), "edited 1", SAVE, "reader-idle", "edited 1", KEEP, "reader-idle", page(saved), "edited 0",
           QUIT, "quit?"], [(saved, theirs)])
    assert n.text() == saved and n.drafts() == 0, (name, n.text(), n.drafts())


def next_start(root, name, kill, theirs, back, keep=True):
    """theirs: the texts the other program writes, one after another."""
    n = Note(root, name)
    writes = list(zip([MINE, *theirs], theirs))
    steps = [f"open {n.note}", SOURCE, "reader-idle", *TYPED]
    for text in theirs:
        steps += ["WAIT", page(text), "edited 0"]
    n.run(steps + ([] if kill else [QUIT, "quit?"]), writes, kill)
    assert n.text() == theirs[-1] and n.drafts() == 1, (name, n.text(), n.drafts())
    n.run(["reader-idle", page(back), "edited 1", SAVE, "reader-idle", "edited 1"])
    # Nobody has answered yet, so both texts are still there.
    assert n.text() == theirs[-1] and n.drafts() == 1, (name, n.text(), n.drafts())
    want = back if keep else theirs[-1]
    n.run(["reader-idle", page(back), KEEP if keep else ACCEPT, "reader-idle", page(want), "edited 0", QUIT, "quit?"])
    assert n.text() == want and n.drafts() == 0, (name, n.text(), n.drafts())


def quiet(root, name, theirs, steps=(), saved=None):
    n = Note(root, name)
    n.run([f"open {n.note}", SOURCE, "reader-idle", *TYPED, "WAIT", page(theirs), "edited 0", *steps, QUIT, "quit?"],
          [(MINE, theirs)])
    assert n.text() == (saved or theirs) and n.drafts() == 0, (name, n.text(), n.drafts())


ADDED = OLD + "\nagent text\n"
MORE = ["writing-select 0 0", "type X", SAVE, "reader-idle", "edited 0"]
JOBS = [
    (undone, "undo"),
    (undone, "elsewhere", ["writing-select 0 0"]),
    (undone, "three-saves", MORE, "X" + MINE),
    # Undo needs an editing view, also when the words went while the user was reading.
    (undone, "reading", [READ, "reader-idle"], MINE, OLD, [SOURCE, "reader-idle"]),
    (undone, "live", [LIVE, "reader-idle"]),
    (undone, "agent-added", [], MINE, ADDED),
    (next_start, "quit", False, [OLD], MINE),
    (next_start, "kill", True, [OLD], MINE),
    (next_start, "quit-added", False, [ADDED], MINE),
    (next_start, "in-steps", False, [OLD, ADDED, ADDED + "and more\n"], MINE + "\nagent text\nand more\n"),
    (next_start, "take-theirs", False, [OLD], MINE, False),
    (quiet, "read-them", MINE.replace("last line", "the very last line")),
    (quiet, "adds-below", MINE + "\nagent text\n"),
    (quiet, "seen", OLD, [UNDO, page(MINE), ACCEPT, "reader-idle", page(OLD), "edited 0"]),
]

with tempfile.TemporaryDirectory(prefix="written-back-") as tmp, ThreadPoolExecutor(4) as pool:
    root = Path(tmp).resolve()
    jobs = [(job[1], pool.submit(job[0], root, *job[1:])) for job in JOBS]
    failed = 0
    for name, job in jobs:
        if job.exception():
            failed += 1
            print(f"{name}: {job.exception()!r}"[:700])
    assert not failed, f"{failed} of {len(jobs)} cases failed"
print("One Undo brings back exactly the words another program wrote over, and the answer keeps them.")
print("Without an Undo they come back at the next start, after a quit and after a kill.")
print("A program that had read the words leaves no draft.")
