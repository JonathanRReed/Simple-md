"""Real programs write a note for ten seconds while the app types into it and saves. No word may go missing.

Usage: real_writers.py APP [SMALL_DISK]. Headless, disposable folders only. Each case has its own app.
SMALL_DISK is an empty folder on a disk of its own with a few MB. It is filled up and freed again.
"""
import concurrent.futures
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import time

exe = Path(sys.argv[1]).resolve()
# macOS can refuse writes inside an app that was just signed.
base = exe.parents[3] if exe.parent.name == "MacOS" else exe.parent
small = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
TEXT = "title\n\nmiddle\n\nend\n"
TIMES = 14


def shell(code, note, *args): return subprocess.Popen(["/bin/sh", "-c", code, "sh", note, *map(str, args)], stdin=subprocess.PIPE)


def slow(note, rng):
    """One shell keeps the note open and writes a line now and then, at last long after the save."""
    rests = [rng.choice([.05, .3, .6, 1.2, 2]) for _ in range(TIMES)]
    other = shell('n=$1; shift; exec >> "$n"; i=0; for r; do sleep $r; echo "theirs-$i."; i=$((i+1)); done', note, *rests)
    return other, [f"theirs-{i}." for i in range(TIMES)]


def tee(note, rng):
    """`tee -a` gets half lines, so that the app meets words that are not finished."""
    other = subprocess.Popen(["tee", "-a", note], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)
    for i in range(TIMES):
        other.stdin.write(f"theirs-".encode()); other.stdin.flush()
        time.sleep(rng.choice([.05, .4, .8]))
        other.stdin.write(f"{i}.\n".encode()); other.stdin.flush()
        time.sleep(rng.choice([.05, .4]))
    other.stdin.close()
    return other, [f"theirs-{i}." for i in range(TIMES)]


def replaces(note, rng):
    """`sed -i` reads the note, writes a new one and puts it in its place. If the app saved in between, sed
    took a word of ours out of the file. The app can't stop that. It has to say so, and Undo has the word."""
    for i in range(TIMES):
        subprocess.run(["sed", "-i", *([""] if sys.platform == "darwin" else []), "-e", f"s/^title.*/&,theirs-{i}./", note], check=True)
        time.sleep(rng.choice([.1, .5, 1]))
    return None, [f"theirs-{i}." for i in range(TIMES)]


def stays(note, rng):
    """It writes, never closes the note, and is still there when the app is gone."""
    rests = [rng.choice([.3, .9, 1.5]) for _ in range(6)]
    other = shell('n=$1; shift; exec >> "$n"; i=0; for r; do sleep $r; echo "theirs-$i."; i=$((i+1)); done; read done', note, *rests)
    return other, [f"theirs-{i}." for i in range(6)]


def play(writer, seed):
    rng = random.Random(seed)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        root = Path(tmp).resolve()/"session-proof"
        (root/"home").mkdir(parents=True, mode=0o700)
        (root/"home/config").write_text("autosave = true\n")
        note, script = root/"note.md", root/"steps"
        note.write_text(TEXT)
        ours = [f"ours{i}x" for i in range(24)]
        steps = [f"open {note}", "menu 51", f"writing-select {len(TEXT)-5} {len(TEXT)-5}", "say"]
        rests = [rng.choice([50, 200, 500, 700]) for _ in ours]
        for word, rest in zip(ours, rests): steps += [f"type {word} ", "menu 52", f"stay {rest}", "say"]
        # The app stays until the other program is done: `wait-for-writer` itself gives up after 3 seconds.
        # Then the last words, and one more look at the note.
        steps += [f"stay {18000-sum(rests)}", "wait-for-writer", "stay 3500", "menu 52", "stay 500", "say", "menu 7", "quit?"]
        script.write_text("\n".join(steps)+"\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
        log = root/"log"
        with log.open("w") as out: run = subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=out)
        while "copied [" not in log.read_text(): assert run.poll() is None; time.sleep(.01)
        other, theirs = writer(note, rng)
        if other and writer is not stays: other.wait(60)
        if writer is stays: time.sleep(10)
        (root/".writer-done").touch()
        code = run.wait(90)
        if writer is stays: other.stdin.close(); other.wait()
        said = log.read_text()
        files = {p.name: p.read_text() for p in root.iterdir() if p.suffix == ".md" or p.name.startswith("simplemd-")}
        # Every word is in the note, or in a file that the app named. In the note it stands once.
        everything = "\n".join(files.values())
        lost = [w for w in ours+theirs if w not in everything]
        if writer is replaces and len(lost) <= said.count("toast [Another program removed words you typed.]"):
            lost = [w for w in lost if w in theirs]
        double = [w for w in ours+theirs if files["note.md"].count(w) > 1]
        unnamed = [n for n in files if n != "note.md" and n not in said]
        assert not (code or lost or double or unnamed), (writer.__name__, seed, code, "lost", lost, "double", double, "unnamed", unnamed, files, said[-1500:])


def full_disk():
    """The disk is full when the last words come. They stay with the app and go into the note once there is room."""
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        root = small/"session-proof"
        root.mkdir()
        home = Path(tmp).resolve()
        (home/"config").write_text("autosave = true\n")
        note, script = root/"note.md", home/"steps"
        note.write_text(TEXT)
        script.write_text("\n".join([f"open {note}", "menu 51", "type mine", "menu 52", "say", "stay 9000", "say"])+"\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
        with note.open("a") as other:
            run = subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE, text=True)
            log = ""
            for line in run.stderr:
                log += line
                if "copied [" in line: break
            time.sleep(.4)
            other.write("theirs\n")
            other.flush()
            with (root/"filler").open("wb", buffering=0) as filler:
                for size in (65536, 4096, 512, 1):
                    try:
                        while True: filler.write(bytes(size))
                    except OSError: pass
        time.sleep(4)
        assert note.read_text() == "mine"+TEXT, note.read_text()
        (root/"filler").unlink()
        log += run.stderr.read()
        assert run.wait(30) == 0 and note.read_text() == "mine"+TEXT+"theirs\n", (note.read_text(), sorted(p.name for p in root.iterdir()), log[-1500:])


def attempt(case):
    try: case[0](*case[1:]); return True
    except Exception as e: print("FAILED", case[0].__name__, str(case[1:]), repr(e)[:6000], flush=True); return False


seeds = range(int(os.environ.get("SEEDS", 3)))
CASES = [(full_disk,)]*(small is not None)+[(play, w, s) for s in seeds for w in (slow, tee, replaces, stays)]
with concurrent.futures.ThreadPoolExecutor(6) as pool: good = list(pool.map(attempt, CASES))
print(sum(good), "of", len(good), "cases passed")
sys.exit(not all(good))
