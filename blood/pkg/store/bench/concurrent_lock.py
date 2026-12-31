"""Prove concurrent saves under load: 2,000 in-process rounds, 2,000 cross-process rounds, two saves
held at the exact step where they meet, a file another program keeps open, and SIGKILL while locked."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time


def start_load(count=2):
    code = "x=1\nwhile True:\n x=(x*1664525+1013904223)&0xffffffff\n"
    return [subprocess.Popen([sys.executable, "-c", code]) for _ in range(count)]


def stop_load(procs):
    for p in procs:
        if p.poll() is None:
            p.kill()
            p.wait()


def on_disk(d):
    """Every name in the folder with its text, for the message of a failed round."""
    out = []
    for p in sorted(d.rglob("*")):
        try:
            out.append(f"{p.relative_to(d)}: {p.read_bytes()[:80]!r}" if p.is_file() else f"{p.relative_to(d)}/")
        except OSError as e:
            out.append(f"{p.relative_to(d)}: {e!r}")
    return "; ".join(out) or "empty folder"


class Worker:
    """A program of its own that opens the note, waits for a word, saves, and says what came of it."""

    def __init__(self, exe, note, tag, rounds=1, mode=""):
        self.p = subprocess.Popen(
            [str(exe), "concurrent-worker", str(note), tag, str(rounds), *([mode] if mode else [])],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

    def go(self):
        self.p.stdin.write(b".")
        self.p.stdin.flush()

    def ready(self):
        got = self.p.stdout.read(1)
        assert got == b".", (got, self.p.poll(), self.p.stderr.read().decode() if self.p.poll() is not None else "")

    def said(self):
        return self.p.stdout.readline().decode().strip()

    def end(self):
        assert self.p.wait(timeout=15) == 0, self.p.stderr.read().decode()

    def kill(self):
        if self.p.poll() is None:
            self.p.kill()
            self.p.wait()


def word(line):
    return line.split(" ")[0]


def check_pair(label, d, bodies, workers, said):
    """One save wins, the other learns of it, and the note holds the winner's text and nothing else.

    Busy means "try again". It passes only if trying again right away finds the newer version."""
    first = " / ".join(said)
    said = list(said)
    for k in (0, 1):
        if word(said[k]) == "busy" and word(said[1 - k]) == "ok":
            workers[k].go()
            said[k] = workers[k].said()
    told = f"{label}: {first}, then {' / '.join(said)}. Disk: {on_disk(d)}"
    assert sorted(map(word, said)) == ["conflict", "ok"], told
    won = 0 if word(said[0]) == "ok" else 1
    entries = sorted(p.name for p in d.iterdir())
    assert entries == ["note.md"] and (d / "note.md").read_text() == bodies[won], told
    return won, first


def run_cross_process(exe, rounds):
    with tempfile.TemporaryDirectory(prefix="store-conc-proc-") as tmp:
        d = Path(tmp)
        note = d / "note.md"
        note.write_text("seed")
        pair = [Worker(exe, note, tag, rounds) for tag in ("proc-a", "proc-b")]
        wins = [0, 0]
        retried = 0
        try:
            for i in range(rounds):
                note.write_text(f"initial-{i}")
                for w in pair:
                    w.go()
                for w in pair:
                    w.ready()
                # Release both processes together on the exact same baseline.
                for w in pair:
                    w.go()
                said = [w.said() for w in pair]
                won, first = check_pair(f"round {i}", d, [f"proc-a-{i}", f"proc-b-{i}"], pair, said)
                wins[won] += 1
                if "busy" in first:
                    retried += 1
                    print(f"round {i} tried again: {first}", flush=True)
            for w in pair:
                w.end()
        finally:
            for w in pair:
                w.kill()
        print(f"processes {rounds} ok a={wins[0]} b={wins[1]} retried={retried} double_loss=0", flush=True)


def run_meeting(exe):
    """The first save stops with the old version aside, so the name is free, and holds the folder.
    The second starts exactly then."""
    for label, wait in (("first save goes on", 0.1), ("first save hangs", None)):
        with tempfile.TemporaryDirectory(prefix="store-conc-meet-") as tmp:
            d = Path(tmp)
            note = d / "note.md"
            note.write_text("initial")
            pair = [Worker(exe, note, "first", mode="halt"), Worker(exe, note, "second", mode="apart")]
            try:
                for w in pair:
                    w.go()
                for w in pair:
                    w.ready()
                pair[0].go()
                pair[0].ready()
                assert not note.exists(), on_disk(d)
                pair[1].go()
                if wait is None:
                    second = pair[1].said()
                    pair[0].go()
                    first = pair[0].said()
                else:
                    time.sleep(wait)
                    pair[0].go()
                    first, second = pair[0].said(), pair[1].said()
                won, seen = check_pair(label, d, ["first-0", "second-0"], pair, [first, second])
                assert won == 0, seen
                for w in pair:
                    w.end()
                print(f"{label}: {seen}", flush=True)
            finally:
                for w in pair:
                    w.kill()


def run_held(exe):
    """Another program keeps the file open, or deleted it and still has it open (Windows).
    The save says busy. Once the other program lets go, the next one works or finds no file."""
    # Wine lets a program open a file that is being deleted, Windows does not.
    for how in ("hold-file", "doom-file") if os.name == "nt" else ("hold-file",):
        with tempfile.TemporaryDirectory(prefix="store-conc-held-") as tmp:
            d = Path(tmp)
            note = d / "note.md"
            note.write_text("initial")
            w = Worker(exe, note, "mine")
            other = None
            try:
                w.go()
                w.ready()
                other = subprocess.Popen([str(exe), how, str(note)], stdout=subprocess.PIPE)
                if other.stdout.read(1) != b".":
                    assert os.name != "nt" and other.wait(timeout=15) == 0, how
                    print(f"{how}: an open file stops no save on this system", flush=True)
                    continue
                w.go()
                first = w.said()
                told = f"{how}: {first}. Disk: {on_disk(d)}"
                assert word(first) == "busy", told
                assert [p.name for p in d.iterdir()] == ["note.md"], told
                other.kill()
                other.wait()
                w.go()
                again = w.said()
                told = f"{how}: {first}, then {again}. Disk: {on_disk(d)}"
                if how == "hold-file":
                    assert word(again) == "ok" and note.read_text() == "mine-0", told
                else:
                    # The other program did delete it.
                    assert again.startswith("err Problem.Missing"), told
                assert len(list(d.iterdir())) == (1 if how == "hold-file" else 0), told
                w.end()
                print(f"{how}: {first}, then {again}", flush=True)
            finally:
                w.kill()
                if other and other.poll() is None:
                    other.kill()
                    other.wait()


def run_kill_while_locked(exe, rounds=25):
    """A killed holder frees the folder at once. The waiting program times its own wait, so a slow
    start or a slow disk on a busy machine does not count. A whole save must still succeed."""
    with tempfile.TemporaryDirectory(prefix="store-kill-lock-") as tmp:
        d = Path(tmp)
        note = d / "note.md"
        worst = {"wait-lock": 0.0, "save-once": 0.0}
        for i in range(rounds):
            for what in worst:
                note.write_text(f"before-{i}")
                pipes = dict(stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                holder = subprocess.Popen([str(exe), "hold-lock", str(d)], **pipes)
                other = None
                try:
                    assert holder.stdout.read(1) == b".", f"holder did not lock at {i}"
                    # No lock file may exist on disk while held.
                    assert [p.name for p in d.iterdir()] == ["note.md"]
                    args = [str(d)] if what == "wait-lock" else [str(note), f"after-{i}"]
                    other = subprocess.Popen([str(exe), what, *args], **pipes)
                    if what == "wait-lock":
                        assert other.stdout.read(1) == b".", f"waiter did not start at {i}"
                    time.sleep(0.04)
                    t_kill = time.monotonic()
                    holder.kill()
                    holder.wait(timeout=5)
                    out, err = other.communicate(timeout=5)
                    ms = (time.monotonic() - t_kill) * 1000.0
                    assert other.returncode == 0, (what, i, other.returncode, out, err)
                    if what == "wait-lock":
                        ms = int(out) / 1000.0
                        # Well before the 500 ms lock timeout once the kernel drops the dead holder's lock.
                        assert ms < 350.0, f"round {i}: waited {ms:.1f} ms for the folder of a killed program"
                        assert note.read_text() == f"before-{i}"
                    else:
                        assert out.strip() == b"saved", (i, out, err)
                        assert note.read_text() == f"after-{i}"
                    worst[what] = max(worst[what], ms)
                    assert [p.name for p in d.iterdir()] == ["note.md"]
                finally:
                    for p in (holder, other):
                        if p and p.poll() is None:
                            p.kill()
                            p.wait()
        print(f"kill_while_locked {rounds} ok wait max_ms={worst['wait-lock']:.1f} whole save max_ms={worst['save-once']:.1f}", flush=True)


def main():
    exe = Path(sys.argv[1])
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
    run_meeting(exe)
    run_held(exe)
    burners = start_load(2)
    try:
        res = subprocess.run([str(exe), "concurrent-threads", str(rounds)], capture_output=True, text=True, timeout=180)
        assert res.returncode == 0, (res.stdout, res.stderr)
        print(res.stdout.strip(), flush=True)
        run_cross_process(exe, rounds)
        run_kill_while_locked(exe, 25)
    finally:
        stop_load(burners)


if __name__ == "__main__":
    main()
