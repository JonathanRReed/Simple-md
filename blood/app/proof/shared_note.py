"""The app types with autosave on while another program adds lines to the same note.

Usage: shared_note.py APP [ROUNDS]. Every word of both sides must be in the note, in a copy
that was kept beside it, or in the recovery draft. Headless, disposable folders only.
"""
import concurrent.futures
import ctypes
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 24


def again(action):
    """Windows refuses for a moment while the app holds the file or puts a new one in its place. An editor tries again."""
    end = time.monotonic()+10
    while True:
        try: return action()
        except (PermissionError, FileNotFoundError):
            if sys.platform != "win32" or time.monotonic() > end: raise
            time.sleep(.002)


def exchange(a, b):
    a, b = os.fsencode(a), os.fsencode(b)
    libc = ctypes.CDLL(None, use_errno=True)
    failed = libc.renamex_np(a, b, 2) if sys.platform == "darwin" else libc.renameat2(-100, a, -100, b, 2)
    if failed: raise OSError(ctypes.get_errno(), "Could not trade the two files")


def stall(child, seed):
    """Freeze the app for moments at a time, as on a computer with too little memory."""
    rng = random.Random(seed+900)
    while child.poll() is None:
        time.sleep(rng.random()*.25)
        child.send_signal(signal.SIGSTOP)
        time.sleep(rng.choice([.02, .1, .3, .7]))
        child.send_signal(signal.SIGCONT)


def replace(swap, note):
    """Put the writer's version in place. Returns what the note held at that moment, and what it held when first tried.

    Windows refuses this while the app saves. Then the writer looks again before each new try, or
    the words of that very save would count as lost by the app.
    """
    first = None
    def once():
        nonlocal first
        now = note.read_bytes()
        first = now if first is None else first
        if sys.platform == "win32":
            os.replace(swap, note)
            return now
        # The app can save between that look and the replacing, more so on a busy computer. Trading the
        # two files in one step tells exactly what was replaced.
        exchange(swap, note)
        now = swap.read_bytes()
        swap.unlink()
        return now
    return again(once), first


def append(note, line):
    # Never make the file: an editor adds to the one it opened.
    with note.open("r+b", buffering=0) as f:
        f.seek(0, os.SEEK_END)
        f.write(line)


def drafts(root):
    found = b""
    for log in (root/".drafts").glob("draft-*.smd"):
        with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
            alone = Path(tmp)/"session-proof"
            (alone/".drafts").mkdir(parents=True, mode=0o700)
            alone.chmod(0o700)
            shutil.copy2(log, alone/".drafts"/log.name)
            found += subprocess.check_output([exe, "--journal-read"], timeout=10,
                env=dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(alone), SIMPLEMD_BLOOD_HOME=str(alone/"home")))
    return found


def attempt(seed):
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp)/"session-proof"
        root.mkdir(mode=0o700)
        (root/"home").mkdir()
        (root/"home/config").write_text("autosave = true\n")
        note = root/"note.md"
        note.write_bytes(b"title\r\n\r\nmiddle\r\n\r\nend\r\n")
        # Editing has to begin first. While another program writes, the app can answer "The file is busy" and stay in reading view.
        ready = root/"home/ready.png"
        steps, mine, other = [f"open {note}", "menu 51", "in-editor", f"shot {ready}"], [], []
        for i in range(30):
            word = f"mine{i:02}x"
            mine.append(word.encode())
            steps += [f"type {word}"] + ["say"]*rng.randrange(1, 12)
            if rng.random() < .3: steps += ["menu 52"]
            if rng.random() < .3: steps += ["reader-idle"]
        steps += ["reader-idle"]*2 + (["menu 7"] if rng.random() < .5 else [])
        (root/"steps").write_text("\n".join(steps)+"\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
        lost_to_writer, after_refusal = set(), set()
        with subprocess.Popen([exe, "--headless-drive", root/"steps"], env=env, stderr=subprocess.PIPE) as child:
            end = time.monotonic()+20
            while not ready.exists() and child.poll() is None and time.monotonic() < end: time.sleep(.005)
            if seed % 4 == 2 and sys.platform != "win32": threading.Thread(target=stall, args=(child, seed), daemon=True).start()
            i = 0
            while child.poll() is None and i < 60:
                line = f"other{i:02}x\r\n".encode()
                if seed % 2:
                    if sys.platform == "win32": again(lambda: append(note, line))
                    else:
                        with note.open("ab", buffering=0) as f:
                            f.write(line)
                else:
                    # Like an editor that saves atomically: read, add, replace.
                    old = again(note.read_bytes)
                    (root/"swap").write_bytes(old+line)
                    # Its own work takes a moment. What the app saves in between disappears from the file, often right at the app's cursor.
                    time.sleep(rng.random()*.06)
                    now, first = replace(root/"swap", note)
                    # What the app wrote between that read and that replace is the writer's own doing.
                    lost_to_writer |= {w for w in mine if w in now and w not in old}
                    after_refusal |= {w for w in mine if w in now and w not in first and w not in old}
                other.append(line.strip())
                i += 1
                time.sleep(rng.random()*.12)
                # One round in three ends with a kill. Words typed after the last look at the log may be gone.
                if seed % 3 == 0 and i == 12:
                    acknowledged = drafts(root)+again(note.read_bytes)
                    child.kill()
                    break
            log = child.communicate(timeout=40)[1]
        kept = b"".join(p.read_bytes() for p in root.iterdir() if p.is_file() and p.name not in ("steps",))
        everything = kept+drafts(root)
        gone = [w for w in mine if w not in everything and w not in lost_to_writer]
        missing = [w for w in other if w not in everything]
        doubled = [w for w in mine+other if note.read_bytes().count(w) > 1]
        if seed % 3 == 0 and i == 12:
            gone = [w for w in gone if w in acknowledged]
            child.returncode = 0
        if gone or missing or doubled: print("seed", seed, "note", note.read_bytes(), flush=True)
        assert child.returncode == 0, (seed, child.returncode, log[-500:])
        return seed, len(other), gone, missing, doubled, log.count(b"Choose which version"), note.read_bytes().count(b"mine"), sorted(p.name for p in root.iterdir()), len(lost_to_writer), len(after_refusal)


def pair(seed):
    """Two running apps on one note and one recovery folder. Each types at its own end."""
    rng = random.Random(seed+7000)
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp)/"session-proof"
        root.mkdir(mode=0o700)
        note = root/"note.md"
        note.write_bytes(b"title\n\n"+b"middle\n\n"*6+b"end\n")
        apps, words, undone = [], [], set()
        for side in range(2):
            home = root/f"home{side}"
            home.mkdir()
            (home/"config").write_text("autosave = true\n")
            steps = [f"open {note}", "menu 51", "in-editor"]+(["key 63233 1"] if side else [])
            run = []
            for i in range(24):
                word = f"side{side}n{i:02}x"
                words.append(word.encode())
                steps += [f"type {word}"]+["say"]*rng.randrange(1, 14)
                run.append(word.encode())
                if rng.random() < .25:
                    steps += ["menu 52"]
                    run = []
                if rng.random() < .3: steps += ["reader-idle"]
                # The other app's words can land between these two. They clear Redo, so what was undone stays undone.
                if rng.random() < .15:
                    steps += ["menu 54", "menu 55"]
                    undone.update(run or [word.encode()])
            script = root/f"steps{side}"
            script.write_text("\n".join(steps+["reader-idle", "reader-idle"])+"\n")
            env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
            apps.append(subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE))
        killed, acknowledged = seed % 3 == 0, b""
        if killed:
            time.sleep(.3+rng.random())
            acknowledged = drafts(root)+again(note.read_bytes)
            apps[0].kill()
        logs = [app.communicate(timeout=60)[1] for app in apps]
        for side, app in enumerate(apps):
            assert app.returncode == 0 or killed and side == 0, (seed, side, app.returncode, logs[side][-600:])
        everything = b"".join(p.read_bytes() for p in root.iterdir() if p.is_file() and not p.name.startswith("steps"))+drafts(root)
        gone = [w for w in words if w not in everything and w not in undone and (not (killed and b"side0" in w) or w in acknowledged)]
        final = note.read_bytes()
        doubled = [w for w in words if final.count(w) > 1]
        return seed, gone, doubled, final.count(b"side0"), final.count(b"side1"), sorted(p.name for p in root.iterdir())


bad = writes = merged = conflicts = overwritten = late = 0
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    for seed, n, gone, missing, doubled, questions, own, names, over, after in pool.map(attempt, range(rounds)):
        writes += n
        merged += own
        conflicts += questions > 0
        overwritten += over
        late += after
        if gone or missing or doubled:
            bad += 1
            print("seed", seed, "writes", n, "own words in file", own, "gone", gone, "missing", missing, "doubled", doubled, "questions", questions, names, flush=True)
print("rounds", rounds, "outside writes", writes, "own words in the note", merged, "rounds with a question", conflicts, "bad", bad,
      "own words overwritten by the other program", overwritten, "of these after a refused replace", late, flush=True)
both = 0
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    for seed, gone, doubled, first, second, names in pool.map(pair, range(rounds//2)):
        both += first > 0 and second > 0
        if gone or doubled:
            bad += 1
            print("pair", seed, "gone", gone, "doubled", doubled, first, second, names, flush=True)
print("pairs", rounds//2, "with words of both in the note", both, "bad", bad, flush=True)
assert both > rounds//8
assert not bad and writes > rounds*8 and merged > rounds*3
