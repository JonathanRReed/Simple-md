"""Prove concurrent saves under load: 2,000 in-process rounds, 2,000 cross-process rounds, and SIGKILL while locked."""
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


def run_cross_process(exe, rounds):
    with tempfile.TemporaryDirectory(prefix="store-conc-proc-") as tmp:
        d = Path(tmp)
        note = d / "note.md"
        note.write_text("seed")
        pa = subprocess.Popen(
            [str(exe), "concurrent-worker", str(note), "proc-a", str(rounds)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        pb = subprocess.Popen(
            [str(exe), "concurrent-worker", str(note), "proc-b", str(rounds)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        a_wins = 0
        b_wins = 0
        try:
            for i in range(rounds):
                note.write_text(f"initial-{i}")
                pa.stdin.write(b".")
                pb.stdin.write(b".")
                pa.stdin.flush()
                pb.stdin.flush()
                assert pa.stdout.read(1) == b".", f"pa ready failed at {i}"
                assert pb.stdout.read(1) == b".", f"pb ready failed at {i}"
                # Release both processes together on the exact same baseline.
                pa.stdin.write(b".")
                pb.stdin.write(b".")
                pa.stdin.flush()
                pb.stdin.flush()
                ra = pa.stdout.readline().decode().strip()
                rb = pb.stdout.readline().decode().strip()
                assert (ra == "ok" and rb == "conflict") or (ra == "conflict" and rb == "ok"), (
                    f"round {i}: ra={ra!r} rb={rb!r}"
                )
                expected = f"proc-a-{i}" if ra == "ok" else f"proc-b-{i}"
                if ra == "ok":
                    a_wins += 1
                else:
                    b_wins += 1
                assert note.read_text() == expected, f"round {i}: disk={note.read_text()!r} expected={expected!r}"
                entries = list(d.iterdir())
                assert len(entries) == 1 and entries[0].name == "note.md", f"round {i}: extras={entries}"
            assert pa.wait(timeout=15) == 0, pa.stderr.read().decode()
            assert pb.wait(timeout=15) == 0, pb.stderr.read().decode()
        finally:
            for p in (pa, pb):
                if p.poll() is None:
                    p.kill()
                    p.wait()
        print(f"processes {rounds} ok a={a_wins} b={b_wins} double_loss=0", flush=True)


def run_kill_while_locked(exe, rounds=25):
    with tempfile.TemporaryDirectory(prefix="store-kill-lock-") as tmp:
        d = Path(tmp)
        note = d / "note.md"
        max_ms = 0.0
        for i in range(rounds):
            note.write_text(f"before-{i}")
            holder = subprocess.Popen(
                [str(exe), "hold-lock", str(d)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            )
            try:
                assert holder.stdout.read(1) == b".", f"holder did not lock at {i}"
                # No lock file may exist on disk while held.
                assert [p.name for p in d.iterdir()] == ["note.md"]
                saver = subprocess.Popen(
                    [str(exe), "save-once", str(note), f"after-{i}"],
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
                time.sleep(0.04)
                t_kill = time.monotonic()
                os.kill(holder.pid, signal.SIGKILL)
                holder.wait(timeout=5)
                out, err = saver.communicate(timeout=5)
                elapsed_ms = (time.monotonic() - t_kill) * 1000.0
                if elapsed_ms > max_ms:
                    max_ms = elapsed_ms
                assert saver.returncode == 0 and out.strip() == "saved", (i, saver.returncode, out, err)
                # Must acquire well before the 500 ms lock timeout once SIGKILL drops the kernel flock.
                assert elapsed_ms < 350.0, f"round {i}: waited {elapsed_ms:.1f} ms after SIGKILL"
                assert note.read_text() == f"after-{i}"
                assert [p.name for p in d.iterdir()] == ["note.md"]
            finally:
                if holder.poll() is None:
                    holder.kill()
                    holder.wait()
        print(f"kill_while_locked {rounds} ok max_ms={max_ms:.1f}", flush=True)


def main():
    exe = Path(sys.argv[1])
    rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 2000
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
