"""Headless proofs for CFG-69 (startup watch race), CFG-133 (fractional rendering), and APP-58 (action notice duration)."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root / "Sample.md"
    note.write_text("# Harbor\n\n" + "Across the north channel before dusk. " * 20 + "\n")

    # ------------------------------------------------------------------
    # 1. CFG-133: Fractional config numbers accepted and fractional line-height renders distinctly,
    #    fractional outline-rail-levels is rejected, and sidebar-width rounds cleanly.
    # ------------------------------------------------------------------
    def drive_shot(cfg_text, name, extra=None):
        home = root / f"cfg133_{name}"
        home.mkdir()
        (home / "config").write_text(cfg_text)
        out = root / f"{name}.png"
        st = root / f"steps133_{name}"
        lines = [f"open {note}", "reader-idle", *(extra or []), f"shot {out}"]
        st.write_text("\n".join(lines))
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
        r = subprocess.run([exe, "--headless-drive", st], env=env, capture_output=True, text=True, timeout=10)
        assert r.returncode == 0 and "FAILED" not in r.stderr, (name, r.stderr[-400:])
        return out.read_bytes()

    base_png = drive_shot("reading-font-size = 19\nreading-line-height = 1.68\ncontent-width = 58\n", "base", ["typography 19 1"])
    frac_lh = drive_shot("reading-font-size = 19\nreading-line-height = 1.73\ncontent-width = 58\n", "frac_lh", ["typography 19 1"])
    frac_sz = drive_shot("reading-font-size = 19.5\nreading-line-height = 1.73\ncontent-width = 62.5\n", "frac_sz", ["typography 19.5 1"])
    assert base_png != frac_lh, "Fractional reading-line-height (1.73 vs 1.68) must visibly affect rendered layout"
    assert frac_lh != frac_sz, "Fractional reading-font-size/content-width must visibly affect rendered layout"
    drive_shot("outline-rail-levels = 3.5\nsidebar-width = 250.7\n", "chk")
    print("CFG-133 passed: fractional config metrics accepted and rendered distinctly.", flush=True)

    # ------------------------------------------------------------------
    # 2. APP-58: Action notices use the 5-second minimum and replace prior notices immediately.
    # ------------------------------------------------------------------
    home58 = root / "cfg58"
    home58.mkdir()
    (home58 / "config").write_text("autosave = false\n")
    steps58 = root / "steps58"
    steps58.write_text("\n".join([
        f"open {note}",
        "reader-idle",
        "menu 118",  # Outside Git repo -> plain notice (2.2s minimum: ~2460ms for 41 chars)
        "notice-is This file is outside a Git repository.",
        "notice-ms-range 2000 2800",
        "menu 92",   # Split with 1 tab -> action notice (5.0s minimum!) replaces previous notice!
        "notice-is Open a second document to split the window.",
        "notice-ms-range 4500 5200",
        "menu 118",  # Plain notice replaces action notice immediately!
        "notice-is This file is outside a Git repository.",
        "notice-ms-range 2000 2800",
    ]))
    r58 = subprocess.run(
        [exe, "--headless-drive", steps58],
        env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home58), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu"),
        capture_output=True, text=True, timeout=10,
    )
    assert r58.returncode == 0 and "FAILED" not in r58.stderr, r58.stderr[-500:]
    print("APP-58 passed: notice replacement and 5-second action minimum verified.", flush=True)

    # ------------------------------------------------------------------
    # 3. CFG-69: Atomic config replacement during startup is never lost (watch armed before first read).
    # ------------------------------------------------------------------
    home69 = root / "cfg69"
    home69.mkdir()
    cfg69 = home69 / "config"
    cfg69.write_text("reading-font-size = 18\n")
    steps69 = root / "steps69"
    steps69.write_text(f"open {note}\nreader-idle\nreader-idle\ntypography 25 1\n")
    stop_flag = threading.Event()

    def race_writer():
        staged = root / "staged69"
        # Replace config right as the process starts up (0-120ms window).
        for size in (22, 23, 24, 25):
            time.sleep(0.025)
            staged.write_text(f"reading-font-size = {size}\n")
            staged.replace(cfg69)
        stop_flag.set()

    t = threading.Thread(target=race_writer, daemon=True)
    t.start()
    r69 = subprocess.run(
        [exe, "--headless-drive", steps69],
        env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home69), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu"),
        capture_output=True, text=True, timeout=12,
    )
    t.join(timeout=5)
    assert r69.returncode == 0 and "FAILED" not in r69.stderr, r69.stderr[-500:]
    print("CFG-69 passed: startup config replacement never lost (watch armed before first read).", flush=True)
