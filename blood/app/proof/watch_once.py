"""WATCH-64, 67, 72, 76, 77 and 78 in the real app with the real folder watcher. The app lists every text a page
showed, so a change told twice, a missed one and a half-written file all show up."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()


def run(root, steps, actions):
    """GO in the steps runs the next action and waits for it. An action that returns a thread keeps writing."""
    (root / "home").mkdir()
    (root / "home/config").write_text("autosave = false\n")
    parts = steps.split("GO\n")
    assert len(parts) == len(actions) + 1
    text = parts[0]
    for i, part in enumerate(parts[1:]):
        text += f"private-paste go{i}\nsay\nwait-for-writer {i}\n" + part
    (root / "steps").write_text(text + "menu 7\nquit?\n", encoding="utf-8")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
    out, threads, at = [], [], 0
    with subprocess.Popen([exe, "--headless-drive", root / "steps"], env=env, stderr=subprocess.PIPE, text=True, encoding="utf-8") as child:
        try:
            for line in child.stderr:
                out.append(line)
                if at < len(actions) and f"copied [go{at}]" in line:
                    if thread := actions[at]():
                        threads.append(thread)
                    (root / f".writer-done{at}").touch()
                    at += 1
            code = child.wait(30)
        finally:
            if child.poll() is None:
                child.kill()
    for thread in threads:
        thread.join()
    log = "".join(out)
    assert code == 0 and at == len(actions) and "FAILED" not in log, (code, at, log)
    # One list per `say-reads`: (name, bytes shown, the last characters).
    return [[(m[1], int(m[2]), m[3].replace("␊", "\n")) for m in re.finditer(r"^read (\S+) (\d+) \[(.*)\]$", block, re.M)]
            for block in log.split("reads done\n")[:-1]]


def put(path, text):
    # The same bytes on every system. Text mode would write other line endings on Windows.
    path.write_bytes(text.encode())


def swap(path, text):
    new = path.with_suffix(".swap")
    put(new, text)
    new.replace(path)


def each_write_once(root):
    # WATCH-67, WATCH-77: in place and by replacement. Later looks at the same version add nothing.
    note = root / "note.md"
    put(note, "start\n")
    texts = [f"revision {i}\n" for i in range(6)]

    def write(i):
        (swap if i % 2 else put)(note, texts[i])
    reads = run(root, f"open {note}\nsay-reads\n" + "GO\nreader-idle\nmenu 4\nreader-idle\nsay-reads\n" * 6,
                [lambda i=i: write(i) for i in range(6)])
    assert reads[1:] == [[("note.md", len(t), t)] for t in texts], reads


def other_names(root):
    # WATCH-76: other files in the folder change nothing here, not even when one takes a name that differs by an ending.
    note = root / "note.md"
    put(note, "start\n")

    def others():
        for i in range(8):
            put(root / f"other{i}.md", "Someone else.\n")
            put(root / "note.md.tmp", f"draft {i}\n")
            (root / "note.md.tmp").replace(root / "note2.md")
        (root / "other0.md").unlink()
    reads = run(root, f"open {note}\nsay-reads\nGO\nreader-idle\nsay-reads\nsource-bytes start␊\nGO\nreader-idle\nsay-reads\n",
                [others, lambda: swap(note, "mine\n")])
    assert reads[1:] == [[], [("note.md", 5, "mine\n")]], reads


def same_text_again(root):
    # A program that writes the same text again is no change. The mark of the real change and the selection stay.
    note = root / "note.md"
    put(note, "one\n\ntwo\n")
    reads = run(root, f"open {note}\nsay-reads\nGO\nreader-idle\nchanges-count 1\nsay-reads\nread-select 0 3\nGO\nreader-idle\nmenu 4\n"
                "reader-idle\nchanges-count 1\nmenu 10\nclipboard-is one\nsay-reads\n",
                [lambda: swap(note, "one\n\nTWO\n"), lambda: swap(note, "one\n\nTWO\n")])
    assert len(reads[1]) == 1 and reads[2] == [], reads


def judged(gaps, check):
    """A right result always counts. A wrong one is tried again only if the machine stopped the writer for so long that the file looked finished."""
    try:
        return check()
    except (AssertionError, UnicodeDecodeError) as e:
        if max(gaps) <= .07:
            raise
        return f"paused for {max(gaps):.3f} s: {str(e)[:200]}"


def streaming(root, lines=150):
    # WATCH-72: no pause is long enough to call the file finished. The page on screen follows, the hidden tab waits.
    front, hidden = root / "front.md", root / "hidden.md"
    for path in (front, hidden):
        put(path, "start\n")
    line = "café 😀 stream\n".encode()
    gaps, writers = [], []
    # Windows says nothing about text added by a program that keeps the file open, until it closes it.
    told_late = os.name == "nt"

    def write():
        with front.open("ab", 0) as a, hidden.open("ab", 0) as b:
            last = time.perf_counter()
            # Half of the early reads end inside a character and are not shown, so there must be many of them.
            for i in range(50 if told_late else lines):
                for part in (line[:4], line[4:]):  # The first part ends inside a character.
                    a.write(part)
                    b.write(part)
                    time.sleep(.008)
                    now = time.perf_counter()
                    gaps.append(now - last)
                    last = now

    def start():
        thread = threading.Thread(target=write)
        thread.start()
        time.sleep(.05)
        writers.append(thread)
        return thread
    reads = run(root, f"open {hidden}\nopen {front}\nsay-reads\nGO\nGO\nreader-idle\nsay-reads\n", [start, lambda: writers[0].join()])[1]
    whole = front.read_bytes()

    def check():
        shown = [r for r in reads if r[0] == "front.md"]
        assert len(shown) >= (1 if told_late or lines < 100 else 3), reads
        for _, size, tail in shown:
            part = whole[:size].decode("utf-8")  # Fails inside a character.
            assert part.endswith(tail) and "\ufffd" not in tail, (size, tail)
        assert [s[1] for s in shown] == sorted({s[1] for s in shown}) and shown[-1][1] == len(whole), reads
        waited = [r[1] for r in reads if r[0] == "hidden.md"]
        assert waited and waited[-1] == len(whole), reads
        # A second look means that the news of the writing came late, as a pause does. A quiet machine shows it once.
        return True if len(waited) == 1 else f"{len(waited)} looks at the hidden note"
    return judged(gaps, check)


def paused_rewrite(root):
    # WATCH-78: a new version stops for 50 ms after its first part, which is valid text. Nobody ever sees that part.
    front, hidden = root / "front.md", root / "hidden.md"
    for path in (front, hidden):
        put(path, "original\n")
    gaps = []  # perf_counter: monotonic moves in steps of 16 ms on Windows.

    def write():
        with front.open("wb", 0) as a, hidden.open("wb", 0) as b:
            begin = time.perf_counter()
            for part in (b"# Prefix\n", b"second part\n", b"third part\n", b"final paragraph\n"):
                a.write(part)
                b.write(part)
                gaps.append(time.perf_counter() - begin)
                begin = time.perf_counter()
                while time.perf_counter() - begin < .05:  # A Mac may stretch a sleep to 0.2 s.
                    pass

    def start():
        thread = threading.Thread(target=write)
        thread.start()
        return thread
    reads = run(root, f"open {hidden}\nopen {front}\nsay-reads\nGO\nreader-idle\nsay-reads\n", [start])[1]
    size = len(front.read_bytes())

    def check():
        assert sorted((r[0], r[1]) for r in reads) == [("front.md", size), ("hidden.md", size)], reads
        return True
    return judged(gaps, check)


def unavailable_then_renamed(root):
    # WATCH-64: the file goes where no note is followed. Files that arrive meanwhile are not taken for it.
    # When it gets a proper name again, the tab follows it there and hears its next change.
    note, away, back = root / "note.md", root / ".parked.md", root / "renamed.md"
    put(note, "mine\n")

    def leave():
        note.rename(away)
        put(root / "sibling.md", "Not the note.\n")
    reads = run(root, f"open {note}\nsay-reads\nGO\nreader-idle\npane-path {note}\nsource-bytes mine␊\nmenu 4\nreader-idle\npane-path {note}\n"
                f"source-bytes mine␊\nsay-reads\nGO\nreader-idle\npane-path {back}\nsource-bytes mine␊\nsay-reads\nGO\nreader-idle\nsay-reads\n",
                [leave, lambda: away.rename(back) and None, lambda: swap(back, "mine too\n")])
    assert reads[1] == [] and reads[3] == [("renamed.md", 9, "mine too\n")], reads


def prove(case):
    end = time.monotonic() + 90
    why = []
    while time.monotonic() < end:
        with tempfile.TemporaryDirectory(prefix="sm-watch-once-") as d:
            root = Path(d).resolve()
            # A busy machine gets shorter runs, down to half a second. That is still long beside a pause of 80 ms.
            got = case(root, max(35, 150 - 15 * len(why))) if case is streaming else case(root)
            if got in (None, True):
                return
            why.append(got)
    raise AssertionError(f"the machine was too busy to write without pauses: {why}")


if __name__ == "__main__":
    cases = [each_write_once, other_names, same_text_again, unavailable_then_renamed]
    with ThreadPoolExecutor(2) as pool:
        jobs = [(case.__name__, pool.submit(prove, case)) for case in cases]
    # These two need a writer that nothing in this process holds up.
    for case in (streaming, paused_rewrite):
        with ThreadPoolExecutor(1) as pool:
            jobs.append((case.__name__, pool.submit(prove, case)))
    failed = 0
    for name, job in jobs:
        if job.exception() is None:
            print("ok:", name)
        else:
            failed += 1
            print("FAIL:", name, repr(job.exception())[-900:])
    assert not failed, failed
