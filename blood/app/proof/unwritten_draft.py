"""The app stops while a note is open in the editor, another program changes the file, and the app starts again.
If nothing was typed there is nothing to choose, so the new file is shown. In every other case it still asks.
A change in the last moment before closing does not keep the note open either."""
from concurrent.futures import ThreadPoolExecutor
import mmap
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
OLD, NEW = "First line.\n", "First line.\nFrom elsewhere.\n"
ASKS = "File > Compare Versions"


class Place:
    def __init__(self, tmp):
        self.root = Path(tmp).resolve()
        self.note = self.root / "H.md"
        self.home = self.root / "home"
        self.note.write_bytes(OLD.encode())

    def drafts(self):
        return sorted(p for p in self.root.rglob("draft-*.smd"))

    def run(self, steps, stop=None, at_say=None):
        """`stop` kills the app at the end of the steps. `at_say` runs at the first `say`."""
        script = self.root / "steps"
        script.write_text(f"open {self.note}\nreader-idle\n" + steps + ("private-paste end\nsay\nwait-for-writer\n" if stop else ""), encoding="utf-8")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(self.home), SIMPLEMD_BLOOD_EDIT_ONLY=str(self.root), SIMPLEMD_BLOOD_DRAW="cpu")
        out = []
        with subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE, text=True, encoding="utf-8") as child:
            try:
                for line in child.stderr:
                    out.append(line)
                    if at_say and line.startswith("windows "):
                        at_say()
                        at_say = None
                    if stop and "copied [end]" in line:
                        child.kill()
                code = child.wait(20)
            finally:
                if child.poll() is None:
                    child.kill()
        log = "".join(out)
        assert "FAILED" not in log and (stop or code == 0), (code, log)
        return log


def shows_new(place):
    log = place.run("say\nsay-status\nsource-bytes First␠line.␊From␠elsewhere.␊\nmenu 84\nreader-idle\nsay-status\n"
                    "source-bytes First␠line.␊From␠elsewhere.␊\nclose-asked \nmenu 7\nquit?\n")
    assert "Draft" not in log and "windows 1 " in log, log
    assert place.note.read_text() == NEW and place.drafts() == [], place.drafts()


def asks(place, text):
    """The words are on the page, the file is as the other program left it, and the draft is still there."""
    log = place.run(f"say-status\nsource-bytes {text}\n", stop=True)
    assert ASKS in log, log
    assert place.note.read_text() == NEW and place.drafts(), place.drafts()


def nothing_typed(place):
    place.run("menu 84\nreader-idle\n", stop=True)
    assert len(place.drafts()) == 1
    place.note.write_bytes(NEW.encode())
    shows_new(place)


def words_typed(place):
    place.run("menu 84\nreader-idle\ntype Mine.\nreader-idle\n", stop=True)
    place.note.write_bytes(NEW.encode())
    asks(place, "Mine.First␠line.␊")
    # That start wrote a new draft that begins with the words and has no edits after them. It asks again.
    carried = place.drafts()
    assert len(carried) == 1 and b"Mine.First line." in carried[0].read_bytes()
    asks(place, "Mine.First␠line.␊")


def typed_and_taken_back(place):
    place.run("menu 84\nreader-idle\ntype Mine.\nmenu 54\nreader-idle\nsource-bytes First␠line.␊\n", stop=True)
    place.note.write_bytes(NEW.encode())
    asks(place, "First␠line.␊")


def older_draft(place):
    # A draft of an earlier version does not say what its first text is.
    place.run("menu 84\nreader-idle\n", stop=True)
    draft, = place.drafts()
    draft.rename(draft.with_name(draft.name.replace("-opened", "")))
    place.note.write_bytes(NEW.encode())
    asks(place, "First␠line.␊")


def emptied(place):
    # An empty file can be half written. The draft is the only copy then.
    place.run("menu 84\nreader-idle\n", stop=True)
    place.note.write_bytes(b"")
    log = place.run("say-status\nsource-bytes First␠line.␊\n", stop=True)
    assert ASKS in log and place.drafts(), log


def gone(place):
    place.run("menu 84\nreader-idle\n", stop=True)
    place.note.rename(place.root / "away.txt")
    text = [d.read_bytes() for d in place.drafts()]
    assert len(text) == 1 and OLD.encode() in text[0]
    script = place.root / "note.md"
    script.write_text("Another note.\n")
    place.note = script
    place.run("say\n", stop=True)
    assert any(OLD.encode() in d.read_bytes() for d in place.drafts())


def normal_end(tag):
    def case(place):
        # The change comes in just before or during the end, seen or not.
        for wait in (0, .02, .1):
            place.note.write_bytes(OLD.encode())

            def change():
                time.sleep(wait)
                place.note.write_bytes(NEW.encode())
            place.run(f"menu 84\nreader-idle\nsay\nmenu {tag}\n" + ("quit?\n" if tag == 7 else "reader-idle\n"), at_say=change)
            shows_new(place)
    return case


def unseen_change(tag, typed=False):
    """The file changes through mapped memory, which sends no event on Linux until it is closed. Closing the note is the first to notice.
    With `typed`, that change removes words the person had saved. The next start offers those."""
    def case(place):
        # The marker for the script stays out of the note's folder, because that folder is watched.
        (place.root / "notes").mkdir()
        place.note = place.note.rename(place.root / "notes" / "H.md")
        before = ("Mine." if typed else "") + OLD
        other = "x" * (len(before) - 1) + "\n"
        held = []

        def change():
            assert place.note.read_text() == before
            held.append(place.note.open("r+b"))
            held.append(mmap.mmap(held[0].fileno(), 0))
            held[1][:] = other.encode()
            (place.root / ".writer-done").touch()
        place.run("menu 84\nreader-idle\n" + ("type Mine.\nmenu 52\nreader-idle\n" if typed else "") +
                  f"say\nwait-for-writer\nmenu {tag}\n" + ("quit?\n" if tag == 7 else "reader-idle\nclose-asked \ntab-count 0\n"), at_say=change)
        for each in reversed(held):
            each.close()
        assert place.note.read_text() == other
        if typed:
            log = place.run("say-status\n", stop=True)
            assert ASKS in log and "Mine.First line." in log, log
        else:
            assert place.drafts() == [], place.drafts()
    return case


CASES = {"nothing typed": nothing_typed, "words typed, and a draft that begins with them": words_typed,
         "typed and taken back": typed_and_taken_back, "a draft of an earlier version": older_draft,
         "an emptied file": emptied, "a file that is gone": gone, "quit": normal_end(7),
         "quit after a change that was not seen": unseen_change(7), "close after a change that was not seen": unseen_change(101),
         "quit after saved words were replaced": unseen_change(7, True), "close the tab": normal_end(101)}


def prove(case):
    with tempfile.TemporaryDirectory(prefix="sm-unwritten-") as tmp:
        case(Place(tmp))


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        jobs = [(name, pool.submit(prove, case)) for name, case in CASES.items()]
    failed = 0
    for name, job in jobs:
        if job.exception() is None:
            print("ok:", name)
        else:
            failed += 1
            print("FAIL:", name, repr(job.exception())[-600:])
    assert not failed, failed
