"""Headless proof: another program reads a note, the user types and the app saves, and then that
program writes its older text back over the user's words.

- A notice says so, once, with an Undo button. It works while typing and while reading.
- One Undo brings back exactly those words, wherever the cursor is, and after several saves.
  Nothing is saved until the user answers, and Save My Version puts the words in the file.
- Without an Undo the words come back at the next start, after a quit and after a kill. They come
  into what the file holds then, so nothing written since is missing. Where they no longer fit,
  both texts stay. The file changes only with the user's answer.
- After a kill they also have what a still older text took out before the app could look.
- After a save that stopped between two names, the next start shows the newest text.
- A program that read the words and changed something else causes no notice and leaves no draft.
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
TOLD = "notice-is Another program removed words you typed."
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
        (self.guard / "Other.md").write_bytes(b"Other\n")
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


def undone(root, name, more=(), saved=MINE, theirs=OLD, undo=(UNDO,)):
    n = Note(root, name)
    n.run([f"open {n.note}", SOURCE, "reader-idle", *TYPED, *more, "WAIT", page(theirs), "edited 0", TOLD, "undo-button",
           *undo, page(saved), "undo-button hidden", "edited 1", SAVE, "reader-idle", "edited 1", KEEP, "reader-idle",
           page(saved), "edited 0", QUIT, "quit?"], [(saved, theirs)])
    assert n.text() == saved and n.drafts() == 0, (name, n.text(), n.drafts())


def next_start(root, name, kill, theirs, back, keep=True, after=(), saved=None, now=None, twice=False):
    """theirs: the texts the other program writes, one after another. after and saved: what the user
    does then and the file it leaves. now: what a program writes before the next start. twice: it
    also writes after a crash with the question open, and once more just before the answer."""
    n = Note(root, name)
    writes = list(zip([MINE, *theirs], theirs))
    steps = [f"open {n.note}", SOURCE, "reader-idle", *TYPED]
    for text in theirs:
        steps += ["WAIT", page(text), "edited 0"]
    n.run(steps + [s.replace("GUARD", str(n.guard)) for s in after] + ([] if kill else [QUIT, "quit?"]), writes, kill)
    assert n.text() == (saved or theirs[-1]) and n.drafts() == 1, (name, n.text(), n.drafts())
    if now:
        n.note.write_bytes(now.encode())
    held = n.text()
    n.run(["reader-idle", page(back), "edited 1", SAVE, "reader-idle", "edited 1"])
    # Nobody has answered yet, so both texts are still there.
    assert n.text() == held and n.drafts() == 1, (name, n.text(), n.drafts())
    if twice:
        held, more, back = held + "again\n", held + "again\nat last\n", back + "again\n"
        n.note.write_bytes(held.encode())
        n.run(["reader-idle", page(back), "WAIT", KEEP if keep else ACCEPT, "reader-idle", "edited 1",
               page(back + "at last\n" if keep else back)], [(held, more)])
        assert n.text() == more and n.drafts() == 1, (name, n.text(), n.drafts())
        held, back = more, back + "at last\n"
    want = back if keep else held
    n.run(["reader-idle", page(back), KEEP if keep else ACCEPT, "reader-idle", page(want), "edited 0", QUIT, "quit?"])
    assert n.text() == want and n.drafts() == 0, (name, n.text(), n.drafts())


def older_still(root, name, kill, keep):
    """Words were taken once, with a notice. The app stops, and a still older text is in the file at the next
    start. After a kill every word the page had is offered, and a line that differs stands there in both forms.
    After a quit only the words that were taken before."""
    n = Note(root, name)
    n.run([f"open {n.note}", SOURCE, "reader-idle", *TYPED, "writing-select 42 42", "type  and later", SAVE, "reader-idle", "edited 0",
           "WAIT", page(MINE), "edited 0", TOLD] + ([] if kill else [QUIT, "quit?"]), [(MINE.replace("last line", "last line and later"), MINE)], kill)
    assert n.text() == MINE and n.drafts() == 1, (name, n.text(), n.drafts())
    n.note.write_bytes(ADDED.encode())
    both = OLD.replace("first line\n", "first line\nMy own words.first line\n")
    back = (both if kill else OLD).replace("last line", "last line and later") + "\nagent text\n"
    n.run(["reader-idle", page(back), "edited 1", SAVE, "reader-idle", "edited 1"])
    assert n.text() == ADDED and n.drafts() == 1, (name, n.text(), n.drafts())
    want = back if keep else ADDED
    n.run(["reader-idle", page(back), KEEP if keep else ACCEPT, "reader-idle", page(want), "edited 0", QUIT, "quit?"])
    assert n.text() == want and n.drafts() == 0, (name, n.text(), n.drafts())


def quiet(root, name, theirs, steps=("notice-is", "undo-button hidden"), saved=None):
    n = Note(root, name)
    n.run([f"open {n.note}", SOURCE, "reader-idle", *TYPED, "WAIT", page(theirs), "edited 0", *steps, QUIT, "quit?"],
          [(MINE, theirs)])
    assert n.text() == (saved or theirs) and n.drafts() == 0, (name, n.text(), n.drafts())


def once(root, name):
    """An agent that goes on writing in a row. Only its first text took words away."""
    n = Note(root, name)
    texts = [OLD, ADDED, OLD + "\nother agent text\n", OLD + "\nother\n"]
    steps = [f"open {n.note}", SOURCE, "reader-idle", *TYPED, "WAIT", TOLD, "undo-button", *["notice-idle"] * 3, "notice-is"]
    for text in texts[1:]:
        steps += ["WAIT", page(text), "edited 0", "notice-is", "undo-button hidden"]
    n.run(steps, list(zip([MINE, *texts], texts)))


def typed_first(root, name):
    """A letter and a click on the button arrive together. The button may not take the letter away."""
    n = Note(root, name)
    n.run([f"open {n.note}", SOURCE, "reader-idle", *TYPED, "WAIT", page(OLD), "writing-select 0 0", "undo-button",
           "type-click Z", "reader-idle", page("Z" + OLD), "undo-button hidden", UNDO, UNDO, page(MINE)], [(MINE, OLD)])


def stopped(root, name):
    """A save that stops while the note has no name, as can happen on Windows. Both versions stand
    beside it. The next start shows the newest text by itself, and one Save gives it its name back."""
    n = Note(root, name)
    n.run([f"open {n.note}", SOURCE, "reader-idle", *TYPED], kill=True)
    (n.guard / "simplemd-conflict-1").write_bytes(MINE.encode())
    n.note.rename(n.guard / "simplemd-old-1")
    n.run(["reader-idle", page(MINE), "edited 1"])
    assert n.drafts() == 1 and not n.note.exists()
    n.run(["reader-idle", page(MINE), f"panel {n.note}", SAVE, "reader-idle", "reader-idle", page(MINE), "edited 0", QUIT, "quit?"])
    assert n.text() == MINE and n.drafts() == 0, (name, n.text(), n.drafts())
    assert len(list(n.guard.glob("simplemd-*"))) == 2


ADDED = OLD + "\nagent text\n"
MORE = ["writing-select 0 0", "type X", SAVE, "reader-idle", "edited 0"]
# The user goes on after the words were taken: in the same tab, or in the note opened again.
BELOW = ["writing-select 29 29", "type  and later", SAVE, "reader-idle", "edited 0"]
AGAIN = ["open GUARD/Other.md", "reader-idle", "menu 103", "reader-idle", "menu 101", "reader-idle", "open GUARD/Plan.md", SOURCE, "reader-idle"]
GREW = OLD.replace("last line", "last line and later")
CLICK = ("undo-button", "click")
JOBS = [
    (undone, "undo"),
    (undone, "elsewhere", ["writing-select 0 0"]),
    (undone, "three-saves", MORE, "X" + MINE),
    (undone, "reading", [READ, "reader-idle"]),
    (undone, "live", [LIVE, "reader-idle"]),
    (undone, "agent-added", [], MINE, ADDED),
    (undone, "click", [], MINE, OLD, CLICK),
    (undone, "click-reading", [READ, "reader-idle"], MINE, OLD, CLICK),
    (undone, "click-live", [LIVE, "reader-idle"], MINE, OLD, CLICK),
    (typed_first, "typed-first"),
    (stopped, "stopped"),
    (once, "once"),
    (next_start, "quit", False, [OLD], MINE),
    (next_start, "kill", True, [OLD], MINE),
    (next_start, "quit-added", False, [ADDED], MINE + "\nagent text\n"),
    (next_start, "in-steps", False, [OLD, ADDED, ADDED + "and more\n"], MINE + "\nagent text\nand more\n"),
    (next_start, "take-theirs", False, [OLD], MINE, False),
    (quiet, "read-them", MINE.replace("last line", "the very last line")),
    (quiet, "adds-below", MINE + "\nagent text\n"),
    (quiet, "seen", OLD, [UNDO, page(MINE), ACCEPT, "reader-idle", page(OLD), "edited 0"]),
]
for keep in (True, False):
    for kill in (True, False): JOBS.append((older_still, f"older-{keep}-{kill}", kill, keep))
    way = "mine" if keep else "theirs"
    for kill in (False, True):
        end = f"{way}-{'kill' if kill else 'quit'}"
        # The user and a program both go on, in other places than the words.
        JOBS.append((next_start, f"both-{end}", kill, [OLD], MINE.replace("last line", "last line and later") + "program\n", keep,
                     BELOW, GREW, GREW + "program\n", True))
        # A program changes the very line the words were in.
        JOBS.append((next_start, f"line-{end}", kill, [OLD], OLD.replace("first line\n", "first line, new\nMy own words.first line\n"), keep,
                     (), None, OLD.replace("first line", "first line, new")))
    # The user goes on in that line, in the same tab and in the note opened again.
    same = OLD.replace("first line", "Later.first line")
    both = OLD.replace("first line\n", "Later.first line\nMy own words.first line\n")
    JOBS.append((next_start, f"typed-{way}", False, [OLD], both, keep, ["undo-button", "writing-select 8 8", "type Later.", "undo-button hidden", SAVE, "reader-idle", "edited 0"], same))
    JOBS.append((next_start, f"again-{way}", False, [OLD], both, keep, [*AGAIN, "writing-select 8 8", "type Later.", SAVE, "reader-idle", "edited 0"], same))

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
print("A notice says it once. Its Undo works while typing, in Live view and while reading.")
print("Without an Undo they come back at the next start into what the file holds then, after a quit and after a kill.")
print("A program that had read the words causes no notice and leaves no draft.")
