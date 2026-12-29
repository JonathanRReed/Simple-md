#!/usr/bin/env python3
"""Another program keeps the note open while the app wants to save it (Windows).

The words stay on the page and in the draft, and once the other program lets go they reach the
file without a key pressed.
Run: busy_file.py APP COMMAND..., where COMMAND is storebench.exe, with wine before it on Linux.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

exe, hold = sys.argv[1], sys.argv[2:]
with tempfile.TemporaryDirectory(prefix="smd-busy-") as td:
    root = Path(td).resolve()
    note = root / "Note.md"
    note.write_bytes(b"before")
    home = root / "home"
    home.mkdir()
    (home / "config").write_text("autosave = true\n", encoding="utf-8")
    busy, script = root / "busy.png", root / "steps"
    script.write_text("\n".join([
        # The app saves by itself only after the first save of a note by hand.
        f"open {note}", "reader-idle", "menu 51", "writing-select 0 0", "type first-", "menu 52", "reader-idle", "edited 0",
        f"shot {root / 'open.png'}", "wait-for-writer 1",
        "type mine-", *["reader-idle"] * 4, "edited 1", f"shot {busy}", "wait-for-writer 2",
        *["notice-idle"] * 4, "edited 0"]) + "\n", encoding="utf-8")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))

    def until(path):
        end = time.monotonic() + 15
        while not path.exists():
            assert app.poll() is None and time.monotonic() < end, (path.name, app.poll())
            time.sleep(0.01)

    with (root / "log").open("w+", encoding="utf-8", errors="replace") as log:
        app = subprocess.Popen([exe, "--headless-drive", str(script)], env=env, stderr=log)
        other = None
        try:
            until(root / "open.png")
            path = str(note) if sys.platform == "win32" else f"Z:{note}"
            other = subprocess.Popen([*hold, "hold-file", path], stdout=subprocess.PIPE)
            assert other.stdout.read(1) == b".", "the note could not be held"
            (root / ".writer-done1").touch()
            until(busy)
            assert note.read_bytes() == b"first-before", note.read_bytes()
            assert list((root / ".drafts").glob("draft-*.smd")), "no draft"
            other.kill()
            other.wait()
            (root / ".writer-done2").touch()
            rc = app.wait(timeout=30)
        finally:
            for p in (app, other):
                if p and p.poll() is None:
                    p.kill()
                    p.wait()
        log.seek(0)
        said = log.read()
    assert rc == 0 and note.read_bytes() == b"first-mine-before", (rc, note.read_bytes(), said)
    left = [p.name for p in root.iterdir() if p.name.startswith(("simplemd-", ".simplemd-"))]
    assert not left, left
print("A note another program held open got its words by itself once that program let go.")
