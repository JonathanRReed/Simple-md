"""WATCH-93: the counts of changes above and below can be clicked while reading, beside the outline, beside the
editor, and on both pages of a split. Every click goes through the same pointer path as a real one."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile

from watch_words_git_parity import atomic_write, run, write_lf

COUNT = 90


def note(name, top="", bottom=""):
    lines = [f"{name}{i:03d} with steady prose for scrolling." for i in range(1, COUNT + 1)]
    lines[0] += top
    lines[-1] += bottom
    return "\n\n".join(lines) + "\n"


def changed(name):
    return note(name, " NEWTOP", " NEWEND")


def press(label):
    return f"at-button {label}\nclick\n"


def proof(steps, *names, width=1000):
    with tempfile.TemporaryDirectory(prefix="sm-change-marks-") as d:
        root = Path(d).resolve()
        for name in names:
            write_lf(root / f"{name}.md", note(name))

        def rewrite():
            for name in names:
                atomic_write(root / f"{name}.md", changed(name))

        opens = "".join(f"open {root / (name + '.md')}\n" for name in names)
        code, out = run(root, f"size {width} 640\n" + opens + steps + "menu 7\nquit?\n", actions=[("copied [ready]", rewrite)])
        assert code == 0 and "FAILED" not in out, (steps, out)
        for name in names:
            assert (root / f"{name}.md").read_text() == changed(name)


WAIT = "private-paste ready\nsay\nwait-for-writer\nreader-idle\n"
LAST = len(note("one", " NEWTOP")) - len("one090 with steady prose for scrolling.\n")


def reading():
    proof(WAIT + "offscreen-changes 0 1\n" + press("Next Change") + "offscreen-changes 1 0\nat NEWEND\n" +
          press("Previous Change") + "offscreen-changes 0 1\nat NEWTOP\n", "one")


def beside_outline():
    proof("menu 34\n" + WAIT + "offscreen-changes 0 1\n" + press("Next Change") + "offscreen-changes 1 0\nat NEWEND\n", "one")


def beside_editor():
    # The change comes in while the editor is open. The source follows the preview to it and back.
    proof("menu 84\n" + WAIT + "offscreen-changes 0 1\n" + press("Next Change") +
          f"offscreen-changes 1 0\npreview-at NEWEND\nsource-at {LAST} {LAST}\n" +
          press("Previous Change") + "offscreen-changes 0 1\npreview-at NEWTOP\nsource-at 0 0\n", "one")


def edits_after_a_jump():
    # A click on a count is no edit and does not move the cursor: typing still goes where it was.
    with tempfile.TemporaryDirectory(prefix="sm-change-marks-") as d:
        root = Path(d).resolve()
        path = root / "one.md"
        write_lf(path, note("one"))
        steps = (f"size 1000 640\nopen {path}\nmenu 84\nwriting-select 3 3\n" + WAIT + press("Next Change") +
                 "type X\noffscreen-changes 0 0\nmenu 52\nreader-idle\nmenu 7\nquit?\n")
        code, out = run(root, steps, actions=[("copied [ready]", lambda: atomic_write(path, changed("one")))])
        assert code == 0 and "FAILED" not in out, out
        assert path.read_text() == "oneX" + changed("one")[3:]


def both_pages(stacked):
    # Wide enough for the first line on one row in every font, so that going back to it ends at the very top.
    proof(WAIT + "menu 108\nmenu 92\n" + ("menu 193\nstack 50\n" if stacked else "") + "split 0 0\n" +
          press("Next Change") + "split 1 0\n" + press("Next Change") + "split 1 1\n" +
          press("Previous Change") + "split 0 1\n" + press("Previous Change") + "split 0 0\n", "one", "two", width=1400)


def right_page_alone():
    # Only the right note changed. The click must use its text, although the left note is shorter.
    with tempfile.TemporaryDirectory(prefix="sm-change-marks-") as d:
        root = Path(d).resolve()
        write_lf(root / "short.md", "# Short\n")
        write_lf(root / "one.md", note("one"))
        steps = (f"size 1400 640\nopen {root / 'short.md'}\nopen {root / 'one.md'}\n" + WAIT +
                 "menu 108\nmenu 92\nsplit 0 0\n" + press("Next Change") + f"split 0 1\nfocused-reader {root / 'one.md'}\nat-right NEWEND\n" +
                 press("Previous Change") + "split 0 0\nat-right NEWTOP\nmenu 7\nquit?\n")
        code, out = run(root, steps, actions=[("copied [ready]", lambda: atomic_write(root / "one.md", changed("one")))])
        assert code == 0 and "FAILED" not in out, out


CASES = [("reading", reading), ("beside the outline", beside_outline), ("beside the editor", beside_editor),
         ("typing after a jump", edits_after_a_jump), ("both pages", lambda: both_pages(False)),
         ("both pages, stacked", lambda: both_pages(True)), ("the right page alone", right_page_alone)]

if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        jobs = [(name, pool.submit(job)) for name, job in CASES]
    failed = 0
    for name, job in jobs:
        if job.exception() is None:
            print("ok:", name)
        else:
            failed += 1
            print("FAIL:", name, str(job.exception())[-700:])
    assert not failed, failed
