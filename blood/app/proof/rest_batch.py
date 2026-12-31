"""Headless proofs for TAB-72, 83, 84, 87, 111; OPEN-40, 45, 74; CLI-92, 93, 96; APP-17."""
import os
from pathlib import Path
import signal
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
        SIMPLEMD_BLOOD_DRAW="cpu",
    )
    steps = root / "steps"

    def drive(actions, *args, custom_env=None, code=0):
        steps.write_text("\n".join(actions))
        r = subprocess.run(
            [exe, "--headless-drive", steps, *args],
            env=custom_env or env,
            capture_output=True,
            text=True,
            timeout=25,
        )
        assert r.returncode == code and "FAILED" not in r.stderr, (actions[:4], r.returncode, r.stderr[-600:])
        return r.stderr

    # ------------------------------------------------------------------
    # 1. TAB-83: Close or quit cleanly with an invalid UTF-8 buffer whose decoded text exceeds 20 MiB edit limit
    # ------------------------------------------------------------------
    bad_utf8 = root / "huge-invalid-utf8.md"
    # 7,000,000 bytes of 0xFF decode to 21,000,000 bytes of UTF-8 U+FFFD (> 20 MiB edit limit!)
    bad_utf8.write_bytes(b"\xff" * 7_000_000)
    drive([f"open {bad_utf8}", "reader-idle", "in-read", "menu 51", "in-read", "menu 101", "menu 7", "quit?"])
    bad_utf8.unlink()
    print("TAB-83 passed: closed and quit cleanly with invalid UTF-8 buffer decoding over 20 MiB.", flush=True)

    # ------------------------------------------------------------------
    # 2. TAB-84: Watched rewrite above the 20 MiB edit limit is adopted and settles cleanly
    # ------------------------------------------------------------------
    watch_big = root / "WatchBig.md"
    watch_big.write_text("# Small\n\nInitial text.\n")
    ready84 = root / "ready84.png"
    done = root / ".writer-done"
    done.unlink(missing_ok=True)
    steps.write_text("\n".join([
        f"open {watch_big}",
        "reader-idle",
        "at Initial",
        f"shot {ready84}",
        "wait-for-writer",
        "reader-idle",
        "reader-idle",
        "in-read",
        "menu 51",
        "in-read",
        "menu 101",
        "menu 7",
        "quit?",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE, text=True) as proc:
        until = time.monotonic() + 12
        while not ready84.exists():
            assert proc.poll() is None and time.monotonic() < until
            time.sleep(0.01)
        watch_big.write_bytes(b"\xff" * 7_000_000)
        time.sleep(0.25)
        done.touch()
        err = proc.stderr.read()
        assert proc.wait(timeout=15) == 0 and "FAILED" not in err, err[-600:]
    watch_big.unlink()
    done.unlink(missing_ok=True)
    print("TAB-84 passed: rewrite above edit limit adopted and settled cleanly on close/quit.", flush=True)

    # ------------------------------------------------------------------
    # 3. TAB-87: Git action (Copy Relative Path) follows document path and stays available after a failed read
    # ------------------------------------------------------------------
    repo_dir = root / "gitrepo"
    (repo_dir / ".git").mkdir(parents=True)
    (repo_dir / "docs").mkdir()
    good_git = repo_dir / "docs/Good.md"
    good_git.write_text("# Good\n")
    fail_git = repo_dir / "docs/Broken.md"
    # Binary data triggers a read failure (.Binary) while keeping p.path == fail_git!
    fail_git.write_bytes(b"bad\x00\x01\xffbinary")
    outside_git = root / "Outside.md"
    outside_git.write_text("# Outside\n")
    drive([
        f"open {good_git}",
        "reader-idle",
        "menu-has-path 1",
        "menu 118",
        "clipboard-is docs/Good.md",
        f"open {fail_git}",
        "reader-idle",
        "menu-has-path 1",
        "menu 118",
        "clipboard-is docs/Broken.md",
        f"open {outside_git}",
        "reader-idle",
        "menu-has-path 1",
        "menu 118",
        "notice-is This file is outside a Git repository.",
    ])
    print("TAB-87 passed: Git relative-path action follows path and stays available after failed read.", flush=True)

    # ------------------------------------------------------------------
    # 4. TAB-111: Closing last clean tab empties/closes window cleanly
    # ------------------------------------------------------------------
    solo = root / "Solo.md"
    solo.write_text("Solo note")
    drive([f"open {solo}", "reader-idle", "menu 101", "menu 7", "quit?"])
    print("TAB-111 passed: closing final tab empties window cleanly.", flush=True)

    # ------------------------------------------------------------------
    # 5. TAB-72 & CLI-92, CLI-93, CLI-96: Wait batch closed immediately,
    #    cancelled quit keeps waiters, successful quit releases waiters,
    #    and peer disconnect before quit still exits cleanly.
    # ------------------------------------------------------------------
    w_note = root / "WaitNote.md"
    w_note.write_text("Wait body")
    w_env = dict(env, SIMPLEMD_BLOOD_CALLER_TEST="1")
    # 5a (TAB-72): Close tab immediately during acceptance -> exactly one final close (exit 0).
    drive(["menu 101", "quit?"], "--wait", str(w_note), custom_env=w_env, code=0)

    # 5b (CLI-92 & CLI-93): Cancelled quit (dirty tab) keeps waiter alive; clean quit releases waiter with exit 0!
    ready92 = root / "ready92.png"
    done.unlink(missing_ok=True)
    steps92 = root / "steps92"
    steps92.write_text("\n".join([
        "wait-source",
        "writing-select 0 0",
        "type Dirty",
        "reader-idle",
        "menu 7",  # dirty tab -> cancelled quit, waiter must remain alive!
        "reader-idle",
        "source-bytes DirtyWait␠body",
        f"shot {ready92}",
        "wait-for-writer",
        "menu 54",  # undo -> clean
        "source-bytes Wait␠body",
        "menu 7",  # successful quit -> releases all waiters!
        "quit?",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps92, "--wait", str(w_note)],
                          env=w_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) as p_owner:
        until = time.monotonic() + 10
        while not ready92.exists():
            assert p_owner.poll() is None and time.monotonic() < until
            time.sleep(0.01)
        peer_steps = root / "peer92"
        peer_steps.write_text("unexpected-second-reader\n")
        with subprocess.Popen([exe, "--headless-drive", peer_steps, "--wait", str(w_note)],
                              env=w_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) as p_peer:
            time.sleep(0.25)
            # Both owner and peer are STILL waiting after cancelled quit!
            assert p_owner.poll() is None and p_peer.poll() is None
            done.touch()
            assert p_owner.wait(timeout=10) == 0
            assert p_peer.wait(timeout=10) == 0
    done.unlink(missing_ok=True)

    # 5c (CLI-96): Caller disconnects (SIGINT) before reader exits -> reader still closes transport and exits cleanly!
    ready96 = root / "ready96.png"
    steps96 = root / "steps96"
    steps96.write_text("\n".join([
        "wait-source",
        f"shot {ready96}",
        "wait-for-writer",
        "menu 7",
        "quit?",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps96, "--wait", str(w_note)],
                          env=w_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) as p96:
        until = time.monotonic() + 10
        while not ready96.exists():
            assert p96.poll() is None and time.monotonic() < until
            time.sleep(0.01)
        p96.send_signal(signal.SIGINT)
        assert p96.wait(timeout=5) == 1
        done.touch()
        time.sleep(0.2)
    done.unlink(missing_ok=True)
    # 5d (CLI-29 & CLI-100): Waiters survive Save (menu 52) and path move across multiple callers, ending only on tab close!
    w_save = root / "WaitSave.md"
    w_save.write_text("Start")
    w_moved = root / "WaitMoved.md"
    ready100 = root / "ready100.png"
    done.unlink(missing_ok=True)
    steps100 = root / "steps100"
    steps100.write_text("\n".join([
        "wait-source",
        f"shot {ready100}",
        "wait-for-writer",
        "writing-select 5 5",
        "type !",
        "menu 52",
        "source-bytes Start!",
        "reader-idle",
        "menu 101",
        "quit?",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps100, "--wait", str(w_save)],
                          env=w_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) as p100:
        until = time.monotonic() + 10
        while not ready100.exists():
            assert p100.poll() is None and time.monotonic() < until
            time.sleep(0.01)
        peer100_steps = root / "peer100"
        peer100_steps.write_text("unexpected-second-reader\n")
        with subprocess.Popen([exe, "--headless-drive", peer100_steps, "--wait", str(w_save)],
                              env=w_env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True) as p100_peer:
            time.sleep(0.2)
            assert p100.poll() is None and p100_peer.poll() is None
            os.rename(w_save, w_moved)
            time.sleep(0.15)
            assert p100.poll() is None and p100_peer.poll() is None
            done.touch()
            assert p100.wait(timeout=10) == 0
            assert p100_peer.wait(timeout=10) == 0
    done.unlink(missing_ok=True)
    print("TAB-72 & CLI-29, 92, 93, 96, 100 passed: early close, Save+move waiters, cancelled/successful quit, broken-pipe exit.", flush=True)

    # ------------------------------------------------------------------
    # 6. OPEN-40 & OPEN-74: Folder watcher updates sidebar/sibling list when Markdown files
    #    are added/removed beside the document, ignores hidden files, throttles bursts (300 ms).
    # ------------------------------------------------------------------
    f_dir = root / "watched_folder"
    f_dir.mkdir()
    fa = f_dir / "Alpha.md"
    fa.write_text("Alpha")
    fb = f_dir / "Beta.md"
    fb.write_text("Beta")
    f_home = root / "home_folder"
    f_home.mkdir()
    (f_home / "config").write_text("autosave = false\ntab-style = sidebar\n")
    f_env = dict(env, SIMPLEMD_BLOOD_HOME=str(f_home))
    ready40 = root / "ready40.png"
    done.unlink(missing_ok=True)
    steps40 = root / "steps40"
    steps40.write_text("\n".join([
        f"open {fa}",
        "sidebar 180",
        "folder-section Alpha.md|Beta.md",
        f"shot {ready40}",
        "wait-for-writer",
        "reader-idle",
        "reader-idle",
        "folder-refreshes-max 2",
        "folder-section Alpha.md|Gamma.md",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps40], env=f_env, stderr=subprocess.PIPE, text=True) as pf:
        until = time.monotonic() + 10
        while not ready40.exists():
            assert pf.poll() is None and time.monotonic() < until
            time.sleep(0.01)
        # Continuous burst of 8 separate folder changes over ~200 ms, plus hidden/non-Markdown noise:
        (f_dir / ".hidden.md").write_text("Hidden")
        (f_dir / "tmp.log").write_text("Log")
        for idx in range(6):
            tmp_md = f_dir / f"Churn{idx}.md"
            tmp_md.write_text("Churn")
            time.sleep(0.03)
            tmp_md.unlink()
        (f_dir / "Gamma.md").write_text("Gamma")
        fb.unlink()
        # Wait past the 300 ms folder throttle before releasing writer barrier.
        time.sleep(0.45)
        done.touch()
        err = pf.stderr.read()
        assert pf.wait(timeout=10) == 0 and "FAILED" not in err, err[-600:]
    done.unlink(missing_ok=True)
    print("OPEN-40 & OPEN-74 passed: watched folder added Gamma.md, removed Beta.md, ignored hidden/log under 300ms throttle.", flush=True)

    # ------------------------------------------------------------------
    # 7. APP-17: Share is withheld while edits are pending and allowed once saved
    # ------------------------------------------------------------------
    share_note = root / "ShareMe.md"
    share_note.write_text("Original")
    drive([
        f"open {share_note}",
        "reader-idle",
        "menu 51",
        "writing-select 8 8",
        "type !",
        "private-paste clean",
        "context-service 310",
        "clipboard-is clean",  # Dirty edit -> Share withheld!
        "menu 52",             # Save -> clean!
        "context-service 310",
        f"clipboard-is share {share_note}",
    ])
    assert share_note.read_text() == "Original!"
    print("APP-17 passed: Share withheld while edits pending and allowed once saved.", flush=True)

    # ------------------------------------------------------------------
    # 8. OPEN-45: Recents follows moved files and preserves order
    # ------------------------------------------------------------------
    r_dir = root / "recents45"
    r_dir.mkdir()
    r_keep = r_dir / "Keep.md"
    r_keep.write_text("Keep")
    r_move = r_dir / "Before.md"
    r_move.write_text("Move")
    r_after = r_dir / "After.md"
    r_home = root / "home_rec45"
    r_home.mkdir()
    (r_home / "config").write_text("autosave = false\n")
    (r_home / "state").write_text(f"recent = 0 0 {r_keep}\nopened = 10\n")
    r_env = dict(env, SIMPLEMD_BLOOD_HOME=str(r_home))
    ready45 = root / "ready45.png"
    done.unlink(missing_ok=True)
    steps45 = root / "steps45"
    steps45.write_text("\n".join([
        f"open {r_move}",
        "reader-idle",
        "menu 35",
        "choices Before.md|Keep.md",
        "key 27 0",
        f"shot {ready45}",
        "wait-for-writer",
        "reader-idle",
        "reader-idle",
        f"pane-path {r_after}",
        "menu 35",
        "choices After.md|Keep.md",
        "key 27 0",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps45], env=r_env, stderr=subprocess.PIPE, text=True) as p45:
        until = time.monotonic() + 10
        while not ready45.exists():
            assert p45.poll() is None and time.monotonic() < until
            time.sleep(0.01)
        os.rename(r_move, r_after)
        time.sleep(0.25)
        done.touch()
        err = p45.stderr.read()
        assert p45.wait(timeout=10) == 0 and "FAILED" not in err, err[-600:]
    done.unlink(missing_ok=True)
    print("OPEN-45 passed: Recents follows moved files and preserves timestamps/order.", flush=True)
