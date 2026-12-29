"""Probe config reads without opening a Settings window."""
import os
from pathlib import Path
import subprocess
import tempfile
from fixtures import nonregular
import sys

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"note.md"
    note.write_text("North pier")
    steps = root/"steps"
    for kind in ("custom","large","fifo","link","defaults"):
        home = root/kind
        home.mkdir()
        config = home/"config"
        text = "reading-font-size=24\nzen-mode=true\nvim=on\nautosave=off\n"
        if kind=="fifo":
            nonregular(config)
        elif kind=="large":
            config.write_bytes((text.ljust(1_000_000)).encode("utf-8"))
        elif kind=="link":
            (root/"target").write_text(text)
            config.symlink_to(root/"target")
        elif kind=="custom":
            config.write_text(text)
        before = config.lstat() if config.exists() else None
        custom = kind in ("custom","link")
        actions = "menu 51\nvim-mode NORMAL\ntype w\ncarets 6,6\n" if custom else ""
        steps.write_text(f"open {note}\nzen 0\ntypography {24 if custom else 19} 1\n{actions}say\n")
        result = subprocess.run([sys.argv[1],"--headless-drive",steps],capture_output=True,text=True,
                                env=dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home),SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
                                timeout=8)
        assert result.returncode==0, (kind,result.stderr[-400:])
        if before:
            after = config.lstat()
            assert (before.st_ino,before.st_mtime_ns)==(after.st_ino,after.st_mtime_ns)
        if kind in ("large","fifo"):
            assert "Cannot read the config" in result.stderr, result.stderr[-300:]
        assert note.read_text()=="North pier"
        print(kind,"passed")
