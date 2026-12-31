"""Another program still writes the note when the user saves it, and rests longer than the save waits.

Usage: late_words.py APP. Headless, disposable folders only. Each case has its own app.
"""
import concurrent.futures
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

exe = Path(sys.argv[1]).resolve()
TEXT = "title\n\nmiddle\n\nend\n"
TOLD = "Another program was still writing"


def shows(text): return "source-bytes "+text.replace("\n", "␊")


def play(name, steps, rest, theirs="theirs\n", autosave=True, last="say", first=(), whole=False):
    """The other program opens the note first, waits for the app's first `say`, rests, writes and closes."""
    base = exe.parents[3] if len(exe.parents) > 3 and exe.parent.name == "MacOS" and exe.parents[2].suffix == ".app" else exe.parent
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        root = Path(tmp).resolve()/"session-proof"
        (root/"home").mkdir(parents=True, mode=0o700)
        (root/"home/config").write_text(f"autosave = {str(autosave).lower()}\n")
        note, script = root/"note.md", root/"steps"
        note.write_text(TEXT)
        (root/"other.md").write_text("other\n")
        first = [f"open {root/name}" for name in first]
        script.write_text("\n".join([*first, f"open {note}", "menu 51", "type mine", "menu 52", "say", *steps, last]) + "\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
        with note.open("r+" if whole else "a") as other:
            run = subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE, text=True)
            log = ""
            for line in run.stderr:
                log += line
                if "copied [" in line: break
            time.sleep(rest)
            other.write(theirs)
        (root/".writer-done").touch()
        log += run.stderr.read()
        assert run.wait(30) == 0, (name, log[-900:])
        beside = {p.name: p.read_text() for p in root.iterdir() if p.is_file() and p.name not in ("note.md", "other.md", "steps", ".writer-done")}
        return note.read_text(), beside, log


def pause(rest, autosave):
    text, beside, log = play("pause", [f"stay {int(rest*1000)+2500}", shows("mine"+TEXT+"theirs\n")], rest, autosave=autosave)
    assert text == "mine"+TEXT+"theirs\n" and not beside, (rest, text, beside, log[-900:])
    assert TOLD in log, log[-900:]


def unsaved():
    # The user typed on, and with autosave off those words stay out of the file.
    text, beside, log = play("unsaved", ["type more", "stay 3500", shows("minemore"+TEXT+"theirs\n")], 1, autosave=False)
    assert text == "mine"+TEXT+"theirs\n" and not beside, (text, beside, log[-900:])
    assert TOLD in log, log[-900:]


def one_line():
    # Both changed the first line. The note and the page stay as they are, and the other version is in a file with a name.
    text, beside, log = play("one line", ["type more", "stay 3500", shows("minemore"+TEXT)], 1, autosave=False,
        theirs=TEXT.replace("title", "title of theirs"), whole=True)
    assert text == "mine"+TEXT and list(beside.values()) == [TEXT.replace("title", "title of theirs")], (text, beside, log[-900:])
    assert list(beside)[0] in log and TOLD not in log, (beside, log[-900:])


def question():
    # The user's unsaved words stand where the last words of the other program go. That needs an answer.
    text, beside, log = play("question", ["key 63233 8", "type more", "stay 3500", "say-status", shows("mine"+TEXT+"more")], 1, autosave=False)
    assert text == "mine"+TEXT+"theirs\n" and not beside and "Compare Versions" in log, (text, beside, log[-900:])


def closed():
    # The tab is gone. Another note shows the message.
    text, beside, log = play("closed", ["menu 101", "stay 3500"], 1, first=["other.md"])
    assert text == "mine"+TEXT+"theirs\n" and not beside, (text, beside, log[-900:])
    assert TOLD in log and "file other.md" in log, log[-900:]


def quits():
    text, beside, log = play("quit", ["hold-for-writer", "menu 7"], .4, last="quit?")
    assert text == "mine"+TEXT+"theirs\n" and not beside, (text, beside, log[-900:])


def silent():
    # It keeps the note open and writes nothing.
    text, beside, log = play("silent", ["stay 2500"], 3, theirs="")
    assert text == "mine"+TEXT and not beside and TOLD not in log, (text, beside, log[-900:])


def attempt(case):
    try: case[0](*case[1:]); return True
    except AssertionError as e: print("FAILED", case[0].__name__, *case[1:], e, flush=True); return False


CASES = [(pause, .3, True), (pause, 1, True), (pause, 5, True), (pause, 1, False), (unsaved,), (one_line,), (question,), (closed,), (quits,), (silent,)]
with concurrent.futures.ThreadPoolExecutor(4) as pool: good = list(pool.map(attempt, CASES))
print(sum(good), "of", len(good), "cases passed")
sys.exit(not all(good))
