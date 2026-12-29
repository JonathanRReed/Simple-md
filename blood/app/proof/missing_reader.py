"""Headless proof that a page whose file is gone stays open, because it is the only copy of that text.

A link, the next file in the folder, and Back all used to replace the page without a question.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()

# Each way to leave, and what is selected after it.
leave = {
    "link": (["at South", "click"], "South body"),
    "neighbor": (["menu 181"], "South body"),
    "back": (["menu 30"], "Gone body␊␊[South](South.md)␊"),
}
with tempfile.TemporaryDirectory() as tmp:
    for name, (actions, shown) in leave.items():
        root = Path(tmp).resolve() / name
        guard = root / "guard"
        guard.mkdir(parents=True)
        first, gone, south = guard / "Atlas.md", guard / "Gone.md", guard / "South.md"
        first.write_text("[Gone](Gone.md)\n", encoding="utf-8")
        gone.write_text("Gone body\n\n[South](South.md)\n", encoding="utf-8")
        south.write_text("South body", encoding="utf-8")
        ready = root / "ready.png"
        steps = root / "steps"
        # Back needs a page to go to, so that case reaches Gone.md by a link.
        way = [f"open {first}", "reader-idle", "at Gone", "click"] if name == "back" else [f"open {gone}"]
        steps.write_text("\n".join([
            *way, "reader-idle", "source-bytes Gone body␊␊[South](South.md)␊",
            f"shot {ready}", "wait-for-writer", "menu 4", "reader-idle", "missing 1", *actions, "reader-idle",
            f"source-bytes {shown}", f"tab-count {1 if name == 'back' else 2}",
            *([] if name == "back" else ["menu 103"]),
            "missing 1", "source-bytes Gone body␊␊[South](South.md)␊",
        ]) + "\n", encoding="utf-8")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "home"), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard),
                   SIMPLEMD_BLOOD_DRAW="cpu")
        with subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE) as p:
            end = time.monotonic() + 10
            while not ready.exists():
                assert p.poll() is None and time.monotonic() < end, p.stderr.read()
                time.sleep(0.01)
            gone.unlink()
            (guard / ".writer-done").touch()
            rc = p.wait(timeout=20)
            err = p.stderr.read().decode("utf-8", "replace")
            assert rc == 0 and "FAILED" not in err, (name, rc, err[-600:])
        print(f"A missing file's page stays open: {name}.", flush=True)
