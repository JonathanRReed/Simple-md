"""Kill the headless app while it types. Reopen each log with the same binary."""
import os
from pathlib import Path
import random
import select
import signal
import subprocess
import sys
import tempfile
import time


def attempt(binary, rng):
    folder = Path(__file__).resolve().parents[2] / "build"
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        root = Path(tmp).resolve() / "session-proof"
        root.mkdir(mode=0o700)
        env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_HOME=tmp)
        failure = rng.randrange(1, 15)
        env["SIMPLEMD_BLOOD_FAIL_WRITE"] = str(failure)
        with subprocess.Popen([binary, "--journal-probe"], env=env, stdout=subprocess.PIPE,
                              bufsize=0) as child:
            ack = b""
            target = rng.randrange(failure + 1, 27)
            try:
                while len(ack) < target:
                    if not select.select([child.stdout], [], [], 5)[0]:
                        raise TimeoutError("journal worker stopped")
                    data = child.stdout.read(32)
                    if not data:
                        raise RuntimeError(f"writer exited {child.wait()} at {ack!r}")
                    ack += data
                time.sleep(rng.uniform(0, 0.003))
            finally:
                child.kill()
                child.wait(timeout=5)
            ack += child.stdout.read()
            assert child.returncode == -signal.SIGKILL and ack == b"." * len(ack)
        recovered = subprocess.check_output([binary, "--journal-read"], env=env, timeout=5)
        expected = "a猫" * 16
        text = recovered.decode("utf-8")
        assert len(ack) <= len(text) <= 32 and text == expected[:len(text)], (ack, text)
        note = root / "test.md"
        if note.exists():
            assert note.read_bytes() in [expected[:n].encode() for n in (6, 15)]
        return len(ack)


if __name__ == "__main__":
    if not os.environ.get("MAC_SLOT_HELD"):
        sys.exit("Run through mac-slot")
    rng = random.Random(20261226)
    count = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
    subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string", "vm.loadavg"], check=True)
    total = 0
    for i in range(count):
        total += attempt(sys.argv[1], rng)
        if (i + 1) % 100 == 0:
            print(i + 1, total, flush=True)
    print(f"{count} kills, {total} acknowledged edits recovered")
