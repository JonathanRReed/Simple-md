"""Headless proof: closing or quitting with trouble keeps the words or asks. SAVE-157, SAVE-176, SAVE-224, LOCK-12.

Each trouble (folder made read-only, file gone, file changed by another program, all with typed words, and
a locked note whose file is gone) meets each way out (tab, window, quit) and each answer. After every run
the words are in the file, in the copy or in the recovery file, unless the person chose to drop them.
The other program's text stays unless the person chose to write over it.
"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
BODY, WORDS, THEIRS = b"words", b"Mine-words", b"Theirs"
WAYS = {"tab": "menu 101", "window": "close-window", "quit": "menu 7"}
GONE = "Could not save “note.md”: The file was moved or deleted. Use Save As."
READ_ONLY = "Could not save “note.md”: The file or folder is read-only. Use Save As."
ASK = "Save changes to “note.md”?"


def recovered(guard, root):
    """Each recovery file by itself, the way the next start reads it."""
    found = []
    for i, log in enumerate(sorted((guard / ".drafts").glob("draft-*.smd"))):
        alone = root / f"alone{i}" / "session-proof"
        (alone / ".drafts").mkdir(parents=True, mode=0o700)
        alone.chmod(0o700)
        (alone / ".drafts").chmod(0o700)
        shutil.copy2(log, alone / ".drafts" / log.name)
        found.append(subprocess.check_output([exe, "--journal-read"], timeout=20, env=dict(
            os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(alone), SIMPLEMD_BLOOD_HOME=str(alone / "home"))))
    return found


def run(tmp, name, trouble, before, after, autosave=False, body=BODY, theirs=THEIRS):
    root = tmp / name
    guard = root / "guard"
    folder = guard / "notes"
    folder.mkdir(parents=True)
    (root / "home").mkdir()
    (root / "home/config").write_text(f"autosave = {str(autosave).lower()}\n", encoding="utf-8")
    note, copy, ready, script = folder / "note.md", guard / "copy.md", root / "ready.png", root / "steps"
    note.write_bytes(body)
    steps = [f"open {note.as_posix()}", "reader-idle", *before, f"shot {ready.as_posix()}", "wait-for-writer", *after]
    script.write_text("\n".join(steps).replace("@COPY", copy.as_posix()).replace("@NOTE", note.as_posix()) + "\n", encoding="utf-8")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE) as p:
        end = time.monotonic() + 20
        while not ready.exists():
            assert p.poll() is None and time.monotonic() < end, (name, p.stderr.read()[-800:])
            time.sleep(0.01)
        if trouble == "gone":
            note.unlink()
        elif trouble == "changed":
            note.write_bytes(theirs)
        elif trouble == "folder":
            folder.chmod(0o500)
        (guard / ".writer-done").touch()
        try:
            rc = p.wait(timeout=30)
        finally:
            p.kill()
            folder.chmod(0o700)
        err = p.stderr.read().decode("utf-8", "replace")
    assert rc == 0 and "FAILED" not in err, (name, rc, err[-900:])
    return note.read_bytes() if note.exists() else None, copy.read_bytes() if copy.exists() else None, recovered(guard, root)


def check(tmp, name, trouble, before, after, want, **more):
    got = run(tmp, name, trouble, before, after, **more)
    assert got == want, (name, got, want)
    return name


def early_quit(tmp):
    root = tmp / "early-quit"
    guard = root / "guard"
    guard.mkdir(parents=True)
    note = guard / "note.md"
    note.write_bytes(BODY)
    before = note.stat()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard),
               SIMPLEMD_BLOOD_DRAW="cpu", SIMPLEMD_BLOOD_RESTORE="1")
    for steps in ([f"open-and-quit {note.as_posix()}", "close-asked", "quit?"],
                  ["reader-idle", "tab-count 1", "source-bytes words", "menu 7", "close-asked", "quit?"]):
        script = root / "steps"
        script.write_text("\n".join(steps) + "\n", encoding="utf-8")
        done = subprocess.run([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE, timeout=30)
        assert done.returncode == 0 and b"FAILED" not in done.stderr, ("early-quit", done.stderr[-600:])
    after = note.stat()
    assert note.read_bytes() == BODY and (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)
    assert recovered(guard, root) == []


TYPED = ["menu 51", "writing-select 0 0", "type Mine-", "reader-idle"]
OPEN = ["tab-count 1", "source-bytes Mine-words"]
AFTER = ["menu 7", "reader-idle", "close-asked", "quit?"]  # Settled: leaving now asks nothing.
LEFT = {"gone": None, "changed": THEIRS, "folder": BODY}
QUESTION = {"gone": GONE, "changed": "Compare 1 different", "folder": READ_ONLY}


def main():
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(8) as pool:
        tmp = Path(tmp).resolve()
        jobs = []

        def case(name, *a, **k):
            jobs.append(pool.submit(check, tmp, name, *a, **k))

        for trouble in ("gone", "changed", "folder"):
            if trouble == "folder" and os.name == "nt":
                continue
            for way, leave in WAYS.items():
                left, ask = LEFT[trouble], "close-asked " + QUESTION[trouble]
                known = ["menu 52", "reader-idle"]
                n = f"{trouble}-{way}-"
                # The trouble is known. Cancel, and a Save As that is cancelled, change nothing.
                case(n + "cancel", trouble, TYPED, [*known, "close-choice cancel", leave, "reader-idle", ask, *OPEN], (left, None, [WORDS]))
                case(n + "no-name", trouble, TYPED, [*known, "close-choice copy", leave, "reader-idle", ask, *OPEN], (left, None, [WORDS]))
                case(n + "copy", trouble, TYPED, [*known, "close-choice copy", "panel @COPY", leave, "reader-idle", ask, *OPEN, *AFTER],
                     (left, WORDS, []))
                # Nobody noticed the trouble yet. It is found before the usual question or by the save after it.
                late = f"{ASK}|{QUESTION[trouble]}"
                asks = late if trouble == "folder" else f"{late}||{QUESTION[trouble]}"
                case(n + "early", trouble, TYPED, ["close-choice save cancel", leave, "reader-idle", f"close-asked {asks}", *OPEN],
                     (left, None, [WORDS]))
            for way, leave in WAYS.items():
                n = f"{trouble}-{way}-"
                if trouble == "gone":
                    case(n + "retry", trouble, TYPED, [*known, "close-choice retry", leave, "reader-idle", ask, *OPEN, "missing 0", *AFTER], (WORDS, None, []))
                    case(n + "discard", trouble, TYPED, [*known, "close-choice discard", leave, "reader-idle", ask, "tab-count 0"], (None, None, []))
                if trouble == "changed":
                    case(n + "keep", trouble, TYPED, [*known, "close-choice keep", leave, "reader-idle", ask, *OPEN, *AFTER], (WORDS, None, []))
                    case(n + "disk", trouble, TYPED, [*known, "close-choice disk", leave, "reader-idle", ask, "tab-count 1", "source-bytes Theirs", *AFTER],
                         (THEIRS, None, []))
                if trouble == "folder":
                    case(n + "retry", trouble, TYPED, [*known, "close-choice retry", leave, "reader-idle", ask, *OPEN], (BODY, None, [WORDS]))
                    # Discard is no answer to this question, so it must not drop anything.
                    case(n + "discard", trouble, TYPED, [*known, "close-choice discard", leave, "reader-idle", ask, *OPEN], (BODY, None, [WORDS]))

        # A locked note without a file: the page is the only copy.
        lock = ["menu 44", "review 1", "reader-idle"]
        seen = ["menu 4", "reader-idle", "missing 1"]
        for way, leave in WAYS.items():
            n, ask = f"locked-{way}-", "close-asked " + GONE
            case(n + "cancel", "gone", lock, [*seen, "close-choice cancel", leave, "reader-idle", ask, "tab-count 1", "review 1"], (None, None, [BODY]))
            case(n + "copy", "gone", lock, [*seen, "close-choice copy", "panel @COPY", leave, "reader-idle", ask, "tab-count 1"], (None, BODY, [BODY]))
            case(n + "retry", "gone", lock, [*seen, "close-choice retry", leave, "reader-idle", ask, "tab-count 1", "missing 0"], (BODY, None, []))
            case(n + "discard", "gone", lock, [*seen, "close-choice discard", leave, "reader-idle", ask, "tab-count 0"], (None, None, []))

        # A quit that comes before the file has been read asks nothing, leaves the file alone and keeps its tab.
        jobs.append(pool.submit(early_quit, tmp))

        bad = [j.exception() for j in jobs if j.exception()]
        for e in bad:
            print("BAD", str(e)[:700], flush=True)
        assert not bad, f"{len(bad)} of {len(jobs)}"
        print(f"{len(jobs)} ways out keep the words or ask.", flush=True)


if __name__ == "__main__":
    main()
