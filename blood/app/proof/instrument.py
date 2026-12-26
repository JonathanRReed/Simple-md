"""Use one compiler workspace for all instrumented app runs in this checkout."""
import contextlib
import fcntl
import shutil
from pathlib import Path


@contextlib.contextmanager
def candidate(mirror):
    root = Path(__file__).resolve().parents[2] / "build"
    root.mkdir(exist_ok=True)
    with (root / "instrument.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        stage = root / "instrument"
        if stage.exists():
            shutil.rmtree(stage)
        shutil.copytree(mirror, stage, ignore=shutil.ignore_patterns("build", "simplemd-blood"))
        try:
            yield stage
        finally:
            shutil.rmtree(stage)
