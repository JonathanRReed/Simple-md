"""Probe config reads without opening a Settings window."""
import os
from pathlib import Path
import stat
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

    # Settings writes must be durable, preserve symlinks, preserve 0640 permissions,
    # keep comments/CRLF intact, and leave existing bytes untouched on failure.
    w_home = root / "write_link_home"
    w_home.mkdir()
    real_cfg = root / "dotfiles_target"
    orig_bytes = b"# Keep comment\r\nautosave = false\r\nreading-font-size = 19\r\n"
    real_cfg.write_bytes(orig_bytes)
    os.chmod(real_cfg, 0o640)
    before_mode = stat.S_IMODE(os.stat(real_cfg).st_mode)
    if os.name != "nt":
        assert before_mode == 0o640, oct(before_mode)
    (w_home / "config").symlink_to(real_cfg)
    steps.write_text(f"open {note}\nreader-idle\nmenu 9\nreader-idle\n")
    rw = subprocess.run([sys.argv[1], "--headless-drive", steps], capture_output=True, text=True,
                        env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(w_home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
                        timeout=10)
    assert rw.returncode == 0, rw.stderr[-400:]
    assert (w_home / "config").is_symlink()
    assert stat.S_IMODE(os.stat(real_cfg).st_mode) == before_mode, oct(stat.S_IMODE(os.stat(real_cfg).st_mode))
    assert real_cfg.read_bytes() == b"# Keep comment\r\nautosave = false\r\nreading-font-size = 21\r\n"
    # Read-only directory refuses write cleanly without damaging target or leaving temp files.
    ro_dir = root / "ro_cfg_dir"
    ro_dir.mkdir()
    ro_cfg = ro_dir / "config"
    ro_cfg.write_bytes(orig_bytes)
    if sys.platform == "win32":
        user = subprocess.check_output(["whoami"], text=True).strip()
        subprocess.run(["icacls", str(ro_dir), "/deny", f"{user}:(W,AD,WD)"], check=True, capture_output=True)
    else:
        os.chmod(ro_dir, 0o500)
    try:
        steps.write_text(f"open {note}\nreader-idle\nmenu 9\nreader-idle\n")
        rro = subprocess.run([sys.argv[1], "--headless-drive", steps], capture_output=True, text=True,
                             env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(ro_dir), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
                             timeout=10)
        assert rro.returncode == 0, rro.stderr[-400:]
        assert ro_cfg.read_bytes() == orig_bytes
        assert sorted(p.name for p in ro_dir.iterdir()) == ["config"]
    finally:
        if sys.platform == "win32":
            subprocess.run(["icacls", str(ro_dir), "/remove:d", user], check=True, capture_output=True)
        else:
            os.chmod(ro_dir, 0o700)
    print("durable symlink/mode-preserving config write passed")
