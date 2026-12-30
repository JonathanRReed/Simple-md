"""Headless proof: words typed while a recovered note gets its first file still belong to that file after a crash."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    guard = root / "guard"
    guard.mkdir()
    home = root / "home"
    home.mkdir()
    (home / "config").write_text("autosave = false\n", encoding="utf-8")
    named = guard / "Named.md"
    steps = root / "steps"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(guard), SIMPLEMD_BLOOD_DRAW="cpu")

    def drive(actions, *args, data=b""):
        steps.write_text("\n".join(actions) + "\n", encoding="utf-8")
        run = subprocess.run([exe, "--headless-drive", steps, *args], env=env, input=data, capture_output=True, timeout=30)
        err = run.stderr.decode("utf-8", "replace")
        assert run.returncode == 0 and "FAILED" not in err, (run.returncode, err[-800:])
        return err

    # Each run ends without closing the note, like a crash.
    drive(["in-read", "menu 51", "writing-select 3 3", "type !", "reader-idle"], "-", data=b"One")
    drive(["reader-idle", "menu 51", "writing-select 4 4", f"panel {named}", "save-type  two", "reader-idle",
           "source-bytes One! two", "edited 1"])
    assert named.read_bytes() == b"One!", named.read_bytes()
    seen = drive(["reader-idle", "source-bytes One! two", "say", f"open {named}", "reader-idle", "menu 60",
                  "reader-idle", "edited 0", "menu 7", "quit?"])
    assert "file Named.md" in seen, seen
    assert named.read_bytes() == b"One! two", named.read_bytes()
    # The note has its file now, so Save writes there and does not ask for a name again.
    second = guard / "Second.md"
    drive(["menu 3", "type One", f"panel {second}", "save-type  two", "edited 1", "menu 52", "edited 0", "menu 7", "quit?"])
    assert second.read_bytes() == b"One two", second.read_bytes()
print("Words typed while a recovered note gets its first file come back for that file.")
