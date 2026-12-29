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
    steps.write_text(f"open {note}\nreader-idle\nmenu 9\nreader-idle\nsay\n")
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
        subprocess.run(["icacls", str(ro_dir), "/deny", f"{user}:(WD,AD)"], check=True, capture_output=True)
    else:
        os.chmod(ro_dir, 0o500)
    try:
        steps.write_text(f"open {note}\nreader-idle\nmenu 9\nreader-idle\nsay\n")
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

    # Symlinked state file must never be clobbered or followed.
    sym_home = root / "sym_state_home"
    sym_home.mkdir()
    victim = root / "victim_state.txt"
    victim.write_text("keep-victim")
    (sym_home / "state").symlink_to(victim)
    steps.write_text(f"open {note}\nreader-idle\nmenu 7\nquit?\n")
    rs = subprocess.run([sys.argv[1], "--headless-drive", steps], capture_output=True, text=True,
                        env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(sym_home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
                        timeout=10)
    assert rs.returncode == 0, rs.stderr[-400:]
    assert (sym_home / "state").is_symlink() and victim.read_text() == "keep-victim"

    # Broken config containing NUL bytes must be refused without overwriting.
    nul_home = root / "nul_cfg_home"
    nul_home.mkdir()
    nul_bytes = b"autosave = false\nreading-font-size = 19\x00\n"
    (nul_home / "config").write_bytes(nul_bytes)
    steps.write_text(f"open {note}\nreader-idle\nmenu 9\nreader-idle\nsay\n")
    rn = subprocess.run([sys.argv[1], "--headless-drive", steps], capture_output=True, text=True,
                        env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(nul_home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root)),
                        timeout=10)
    assert rn.returncode == 0 and "Cannot read the config" in rn.stderr, rn.stderr[-400:]
    assert (nul_home / "config").read_bytes() == nul_bytes

    # Two concurrent processes updating different keys in config must preserve both updates.
    conc_home = root / "conc_home"
    conc_home.mkdir()
    (conc_home / "config").write_text("autosave = false\nsource-wrap = true\nsource-line-numbers = false\n")
    s_a = root / "steps_a"; s_a.write_text(f"open {note}\nreader-idle\nmenu 58\nreader-idle\nmenu 7\nquit?\n")
    s_b = root / "steps_b"; s_b.write_text(f"open {note}\nreader-idle\nmenu 56\nreader-idle\nmenu 7\nquit?\n")
    cenv = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(conc_home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    pa = subprocess.Popen([sys.argv[1], "--headless-drive", s_a], env=cenv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    pb = subprocess.Popen([sys.argv[1], "--headless-drive", s_b], env=cenv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    _, ea = pa.communicate(timeout=15)
    _, eb = pb.communicate(timeout=15)
    assert pa.returncode == 0 and pb.returncode == 0, (pa.returncode, pb.returncode, ea[-300:], eb[-300:])
    final_cfg = (conc_home / "config").read_text()
    assert "source-wrap = false" in final_cfg and "source-line-numbers = true" in final_cfg, final_cfg
    print("state symlink guard, NUL config refusal, and two-process config lock passed")
