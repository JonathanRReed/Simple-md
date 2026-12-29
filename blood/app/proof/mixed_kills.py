"""Kill the app while it types in turn into several open notes, with autosave on and off.

Usage: mixed_kills.py APP [ROUNDS] [SEED]. For every note, the file or its recovery draft must
hold each word typed before the last confirmed pause, in order, and never a word of another note.
"""
import concurrent.futures
import os
from pathlib import Path
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 60
first = int(sys.argv[3]) if len(sys.argv) > 3 else 0
killed = 1 if sys.platform == "win32" else -signal.SIGKILL


def read(log):
    """The app's own reader takes one draft at a time."""
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        alone = Path(tmp)/"session-proof"
        (alone/".drafts").mkdir(parents=True, mode=0o700)
        alone.chmod(0o700)
        shutil.copy2(log, alone/".drafts"/log.name)
        return subprocess.check_output([exe, "--journal-read"], timeout=10, text=True,
            env=dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(alone), SIMPLEMD_BLOOD_HOME=str(alone/"home")))


def attempt(seed):
    rng = random.Random(seed+51206)
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        root = Path(tmp)/"session-proof"
        root.mkdir(mode=0o700)
        (root/"home").mkdir()
        (root/"home/config").write_text("autosave = "+("true" if seed % 2 == 0 else "false")+"\n")
        notes = [root/f"{j}.md" for j in range(3)]
        steps, typed, pauses, undone = [], [[], [], []], [], [set()]
        for j, note in enumerate(notes):
            note.write_text(f"note{j}")
            steps += [f"open {note}", "menu 51"]
        for i in range(40):
            j = rng.randrange(3)
            typed[j].append(f"n{j}w{i:02}-")
            steps += [f"open {notes[j]}", f"type {typed[j][-1]}"]
            if rng.random() < .15: steps.append("menu 52")
            if rng.random() < .2:
                steps += ["menu 54", "menu 55"]
                undone[-1].add(j)
            if rng.random() < .3:
                pauses.append([len(w) for w in typed])
                undone.append(set())
                steps += ["reader-idle", f"private-paste pause{len(pauses)-1}.", "say"]
        steps += ["reader-idle"]*4
        (root/"steps").write_text("\n".join(steps)+"\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_DRAW="cpu")
        target, seen = rng.randrange(len(pauses)), -1
        with subprocess.Popen([exe, "--headless-drive", root/"steps"], env=env, stderr=subprocess.PIPE, text=True) as child:
            log = []
            for line in child.stderr:
                log.append(line)
                if f"copied [pause{target}." in line:
                    seen = target
                    time.sleep(rng.random()*.4)
                    child.kill()
                    break
            child.communicate(timeout=20)
        assert seen == target and child.returncode == killed, (seed, child.returncode, "".join(log)[-400:])
        versions = [[note.read_text()] for note in notes]
        for log in (root/".drafts").glob("draft-*.smd"):
            raw = log.read_bytes()
            owner, = [j for j, note in enumerate(notes) if str(note).encode() in raw or note.as_posix().encode() in raw]
            versions[owner].append(read(log))
        for j, found in enumerate(versions):
            states = ["".join(typed[j][:k])+f"note{j}" for k in range(len(typed[j])+1)]
            assert all(text in states for text in found), (seed, j, "a version that was never on screen", found)
            kept = max(states.index(text) for text in found)
            # A stop between Undo and Redo rightly finds the undone text.
            assert kept >= pauses[target][j] or j in undone[target+1], (seed, j, "words lost", pauses[target][j], kept, found)
        return sum(pauses[target]), sum(len(v)-1 for v in versions)


started = time.monotonic()
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    done = list(pool.map(attempt, range(first, first+rounds)))
words, drafts = map(sum, zip(*done))
assert words > rounds*5 and drafts > rounds//4
print("kills", rounds, "confirmed words kept", words, "drafts read", drafts, "seconds", round(time.monotonic()-started), flush=True)
