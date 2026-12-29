"""Window proofs for CLI-29, CLI-100, TAB-65, TAB-129, TAB-132, and OUT-55.

Do NOT run while windows are forbidden. Run via `tools/proofs` or `--window-drive`
under `MAC_SLOT_HELD=1` once windows are permitted.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root / "profile"
    home.mkdir()
    (home / "config").write_text("autosave = false\n")
    env = dict(
        os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
    )
    steps = root / "steps"

    def run_window(actions, *args, custom_env=None):
        steps.write_text("\n".join(actions + ["cmd q", "quit?"]))
        r = subprocess.run(
            [exe, "--window-drive", steps, *args],
            env=custom_env or env,
            capture_output=True,
            text=True,
            timeout=25,
        )
        assert r.returncode == 0 and "FAILED" not in r.stderr, (actions[:4], r.returncode, r.stderr[-600:])
        return r.stderr

    # 1. CLI-29 & CLI-100: Multiple --wait callers remain blocked across Save As (menu 53) until tab closes.
    w_src = root / "WaitSrc.md"
    w_src.write_text("Start")
    w_dest = root / "WaitDest.md"
    w_env = dict(env, SIMPLEMD_BLOOD_CALLER_TEST="1")
    steps_w = root / "steps-wait"
    steps_w.write_text("\n".join([
        "wait-source",
        "writing-select 5 5",
        "type !",
        f"panel {w_dest}",
        "menu 53",
        "reader-idle",
        f"shown {w_dest}",
        "menu 101",
        "cmd q",
        "quit?",
    ]))
    with subprocess.Popen([exe, "--window-drive", steps_w, "--wait", str(w_src)],
                          env=w_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) as p1:
        time.sleep(0.35)
        peer_steps = root / "peer-wait"
        peer_steps.write_text("unexpected-second-reader\n")
        with subprocess.Popen([exe, "--window-drive", peer_steps, "--wait", str(w_src)],
                              env=w_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) as p2:
            assert p1.wait(timeout=15) == 0, p1.stderr.read()[-500:]
            assert p2.wait(timeout=15) == 0
    assert w_dest.read_text() == "Start!"

    # 2. TAB-65: Group close stops on cancelled close of a dirty tab while keeping pinned tabs intact.
    t1, t2, t3 = root / "One.md", root / "Two.md", root / "Three.md"
    for f, body in ((t1, "One"), (t2, "Two"), (t3, "Three")):
        f.write_text(body)
    run_window([
        f"open {t1}", "menu 39",  # Pin One.md
        f"open {t2}", "menu 51", "writing-select 3 3", "type X",  # Dirty Two.md
        f"open {t3}", "cmd 1",
        "panel cancel", "menu 184",  # Close Other Tabs hits dirty Two.md -> cancels and stops!
        "tabs count 3",
        "cmd 2", "panel discard", "menu 101",  # Discard Two.md so quit succeeds cleanly
    ])

    # 3. TAB-132: Discarding dirty edits then Reopen Closed Tab reads disk in Read mode (no discarded edits).
    d_note = root / "DiscardReopen.md"
    d_note.write_text("OnDisk")
    run_window([
        f"open {d_note}",
        "menu 51",
        "writing-select 6 6",
        "type UnsavedJunk",
        "panel discard",
        "menu 101",
        "cmd-shift T",  # Reopen Closed Tab
        "reader-idle",
        "in-read",
        "source-bytes OnDisk",
    ])
    assert d_note.read_text() == "OnDisk"

    # 4. TAB-129: Right-clicked inactive tab supports Duplicate and Move via tab context menu.
    m_a, m_b = root / "TabA.md", root / "TabB.md"
    m_a.write_text("BodyA")
    m_b.write_text("BodyB")
    m_dup = root / "TabA-dup.md"
    m_moved = root / "TabA-moved.md"
    run_window([
        f"open {m_a}", f"open {m_b}",
        f"panel {m_dup}", "tabs context 74 0",  # Duplicate inactive TabA
        "reader-idle",
        f"panel {m_moved}", "tabs context 75 0",  # Move inactive TabA
        "reader-idle",
    ])
    assert m_dup.read_text() == "BodyA"
    assert m_moved.read_text() == "BodyA" and not m_a.exists()

    # 5. OUT-55: Command+P invokes Print while keeping the current file active.
    p_note = root / "PrintKey.md"
    p_note.write_text("# Print Check\n\nStill active.\n")
    p_env = dict(env, SIMPLEMD_BLOOD_OUTPUT_TEST="real")
    log = run_window([f"open {p_note}", "reader-idle", "cmd p", f"shown {p_note}"], custom_env=p_env)
    assert "print:" in log, log[-500:]

    print("Window proofs (CLI-29, CLI-100, TAB-65, TAB-129, TAB-132, OUT-55) passed.")
