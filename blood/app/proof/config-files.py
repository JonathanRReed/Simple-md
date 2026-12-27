"""Run with tools/proofs APP config-files.py."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory(dir=Path.cwd()/"build") as tmp:
    root = Path(tmp)
    config = root/"config"
    note = root/"note.md"
    note.write_bytes(b"original")
    env = dict(os.environ,SIMPLEMD_BLOOD_HOME=tmp,SIMPLEMD_BLOOD_EDIT_ONLY=tmp)

    def drive(commands):
        steps = root/"steps"
        steps.write_text(f"open {note}\ncmd ,\n{commands}cmd q\nquit?\n")
        subprocess.run([sys.argv[1],"--window-drive",steps],env=env,timeout=10,check=True)

    for kind in ("fifo","loop","dangling","large","encoding"):
        if kind == "fifo":
            os.mkfifo(config)
        elif kind in ("loop","dangling"):
            config.symlink_to("config" if kind == "loop" else "missing")
        else:
            config.write_bytes(b"x"*1_000_000 if kind == "large" else b"\xff")
        old = config.lstat()
        drive("settings-issue Cannot read\nsetting 4 12\nsettings-issue Cannot read\n")
        new = config.lstat()
        assert (new.st_ino,new.st_mtime_ns) == (old.st_ino,old.st_mtime_ns)
        assert not (root/"missing").exists()
        config.unlink()
    assert note.read_bytes() == b"original"
    drive("setting-is 15 1\nsetting-is 14 1\nmenu 44\nmenu 44\nmenu 51\ncommit abcdefghijkl\n"+"pause\n"*9+
          "setting 15 0\npanel cancel\n")
    assert note.read_bytes() == b"abcdefghijkloriginal"
