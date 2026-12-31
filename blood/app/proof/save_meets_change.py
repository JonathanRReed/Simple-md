"""Headless proof: another program writes into the note at the very moment of a save, with autosave off and on.
One Command S is enough: the file ends with both texts and the app can quit. SAVE-154."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import threading
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
seed = int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(10**6)


def once(root, i):
    home, guard = root/f"home{i}", root/f"guard{i}"
    home.mkdir()
    guard.mkdir()
    note, steps = guard/"note.md", home/"steps"
    note.write_bytes(b"base\n")
    # Three quarters save by hand, the rest with autosave on.
    (home/"config").write_text(f"autosave = {str(i % 4 == 2).lower()}\n")
    steps.write_text("\n".join([f"open {note.as_posix()}", "menu 51", "type Mine-", "say-status", "wait-for-writer", "menu 52", "notice-idle", "say-status", "menu 7", "quit?"])+"\n")
    wait = random.Random(seed*100+i).random()*.02

    def theirs():
        # Mostly right after the app has written its new version beside the note, else at any moment.
        end = time.monotonic()+5
        while i % 8 and len(os.listdir(guard)) < before+1 and time.monotonic() < end:
            pass
        time.sleep(0 if i % 8 else wait)
        for _ in range(200):
            try:
                with note.open("r+b") as f:  # It never makes a new file, as "ab" can.
                    f.seek(0, 2)
                    f.write(b"theirs\n")
                return
            except OSError:  # Between two names, or on Windows while the save has the file.
                time.sleep(.001)
    said, writer = [], threading.Thread(target=theirs)
    with subprocess.Popen([exe, "--headless-drive", steps], stderr=subprocess.PIPE, text=True, env=dict(
            os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard), SIMPLEMD_BLOOD_DRAW="cpu")) as app:
        for line in app.stderr:
            said.append(line.strip())
            if len(said) == 1:
                before = len(os.listdir(guard))+1  # and the mark of the next line
                writer.start()
                (guard/".writer-done").touch()
        code = app.wait(60)
    writer.join()
    got = note.read_bytes()
    beside = {p.name: p.read_bytes() for p in guard.iterdir() if p.name not in ("note.md", ".writer-done") and p.is_file()}
    # A program that writes after the app has gone has the last word in the file. No copy stays beside it.
    return None if (got, code, beside) == (b"Mine-base\ntheirs\n", 0, {}) else (i, wait, got, beside, code, said)


with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(3) as pool:
    root = Path(tmp).resolve()
    bad = [x for x in pool.map(lambda i: once(root, i), range(24)) if x]
    assert not bad, f"seed {seed}, {len(bad)} of 24: {bad[:3]}"
    print("24 saves met a change of another program, and each file has both texts.")
