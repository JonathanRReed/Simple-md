"""Run independent cases against the same generated notes and disposable profile."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time


def wait_marker(proc, marker):
    until = time.monotonic()+15
    while not marker.exists():
        if proc.poll() is not None or time.monotonic() >= until:
            proc.kill()
            raise AssertionError((marker.name, proc.communicate()[1][-500:]))
        time.sleep(.01)


def finish_drive(proc):
    try:
        log = proc.communicate(timeout=25)[1]
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.communicate()
        raise
    assert not proc.returncode, log[-500:]


def source(text):
    return "source-bytes " + text.replace("\r", "␍").replace("\n", "␊").replace(" ", "␠")


def prove(cases, *, state=None, timeout=15):
    assert os.environ["MAC_SLOT_HELD"]
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve() / "session-proof"
        root.mkdir()
        (root/"profile").mkdir()
        (root/"profile/config").write_text("autosave = false\n")
        if state is not None:
            (root/"profile/state").write_text(state)
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"profile"),
                   SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
        steps = root/"steps"
        failures = []
        for name, notes, actions in cases:
            paths = []
            for i, body in enumerate(notes):
                suffix = "mdx" if name.endswith("-mdx") else "md"
                path = root/f"{name}-{i}.{suffix}"
                path.write_bytes(body.encode())
                paths.append(path)
            steps.write_text("\n".join([f"open {paths[0]}", *actions]).format(*paths))
            try:
                run = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env,
                                     capture_output=True, text=True, timeout=timeout)
            except subprocess.TimeoutExpired:
                print("Timed out in", name, flush=True)
                raise
            for path, body in zip(paths, notes):
                assert path.read_bytes() == body.encode(), path
            if run.returncode:
                print(name, run.stderr[-500:])
                failures.append(name)
        assert not failures, failures
        print(len(cases), "cases passed")
