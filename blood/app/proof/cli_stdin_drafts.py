"""Headless proofs for CLI-17/26/29/42/43/88/95/100/146/148, TAB-70/73/90, OPEN-02, and SAVE-89/147/183."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()


def run_drive(root, actions, args=(), stdin_bytes=b"", autosave=False, home=None, guard=None, expected_rc=0):
    h = home or (root / "home")
    h.mkdir(parents=True, exist_ok=True)
    if not (h / "config").exists():
        (h / "config").write_text(f"autosave = {'true' if autosave else 'false'}\n")
    g = guard or root
    steps = root / f"steps_{time.monotonic_ns()}"
    steps.write_text("\n".join(actions) + "\n")
    env = dict(
        os.environ,
        SIMPLEMD_BLOOD_HOME=str(h),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(g),
        SIMPLEMD_BLOOD_DRAW="cpu",
    )
    res = subprocess.run(
        [exe, "--headless-drive", steps, *args],
        env=env,
        input=stdin_bytes,
        capture_output=True,
        timeout=20,
    )
    err = res.stderr.decode("utf-8", "replace")
    assert res.returncode == expected_rc and "FAILED" not in err, (expected_rc, res.returncode, err[-800:])
    return err


def until(proc, path, timeout=8.0):
    end = time.monotonic() + timeout
    while not path.exists():
        assert proc.poll() is None, proc.stderr.read().decode("utf-8", "replace")
        assert time.monotonic() < end, f"timed out waiting for {path}"
        time.sleep(0.01)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()

    # ------------------------------------------------------------------
    # 1. CLI-26 & CLI-148: Ordinary stdin is unlocked, nonempty stdin is
    #    marked dirty immediately, Save prompts for a path suggesting the
    #    previously active file's folder, and edits can be saved.
    # ------------------------------------------------------------------
    d1 = root / "stdin_save"
    d1.mkdir()
    prev_dir = d1 / "prev_folder"
    prev_dir.mkdir()
    prev_note = prev_dir / "Existing.md"
    prev_note.write_text("# Existing\n")
    saved_stdin = prev_dir / "from-stdin.md"

    # First launch with Existing.md so o.last_folder is recorded, or open Existing.md then open stdin in-session
    # Test A: Direct ordinary stdin `-` with nonempty bytes -> unlocked, dirty immediately, can edit and Save prompts for path!
    g1 = d1 / "g1"
    g1.mkdir()
    h1 = d1 / "h1"
    out1 = g1 / "saved-direct.md"
    log1 = run_drive(
        d1,
        [
            "in-read",
            "review 0",
            "edited 1",
            "menu 37",
            "choices",
            "link-state disabled",
            "menu 51",
            "writing-select 0 0",
            "type Prefix:",
            "source-bytes Prefix:Piped body",
            f"panel {out1}",
            "menu 52",
            "reader-idle",
            "edited 0",
            "menu 7",
            "quit?",
        ],
        args=["-"],
        stdin_bytes=b"Piped body",
        home=h1,
        guard=g1,
    )
    assert out1.read_bytes() == b"Prefix:Piped body", out1.read_bytes()

    # Test B: Empty ordinary stdin `-` is NOT marked dirty and closes cleanly without prompting.
    g1e = d1 / "g1e"
    g1e.mkdir()
    h1e = d1 / "h1e"
    run_drive(
        d1,
        ["in-read", "review 0", "edited 0", "menu 7", "quit?"],
        args=["-"],
        stdin_bytes=b"",
        home=h1e,
        guard=g1e,
    )

    # Test C (CLI-148): Suggest previously active file's folder when saving stdin.
    g1c = d1 / "g1c"
    g1c.mkdir()
    sub1 = g1c / "active-folder"
    sub1.mkdir()
    active = sub1 / "Active.md"
    active.write_text("# Active\n")
    out1c = sub1 / "stdin-saved.md"
    run_drive(
        d1,
        [
            f"open {active}",
            "reader-idle",
            "stdin-open stdin.md Fresh piped note",
            "edited 1",
            f"panel {out1c}",
            "menu 52",
            "reader-idle",
            f"panel-folder {sub1}",
            "menu 7",
            "quit?",
        ],
        home=d1 / "h1c",
        guard=g1c,
    )
    assert out1c.read_bytes() == b"Fresh piped note"
    print("CLI-26 & CLI-148 passed: ordinary stdin dirty on open, editable, suggests previous active folder, saves cleanly.", flush=True)

    # ------------------------------------------------------------------
    # 2. SAVE-183: Quit rejects stdin during settlement, and a retry
    #    after cancellation is recoverable BEFORE the first edit.
    # ------------------------------------------------------------------
    d2 = root / "save183"
    d2.mkdir()
    g2 = d2 / "guard"
    g2.mkdir()
    h2 = d2 / "home"
    h2.mkdir()
    (h2 / "config").write_text("autosave = false\n")
    dirty_note = g2 / "Dirty.md"
    dirty_note.write_text("Original")
    # Open dirty note, edit it, try Quit (headless close_choice cancels quit -> settlement rejects stdin mid-quit),
    # then verify retry after cancellation writes a recovery draft before any edit!
    run_drive(
        d2,
        [
            f"open {dirty_note}",
            "reader-idle",
            "menu 51",
            "writing-select 0 0",
            "type X",
            "quit-rejects-stdin stdin.md RejectedDuringQuit",
            "reader-idle",
            "menu 54",  # undo edit on Dirty.md so only the retried stdin draft remains for recovery
            "stdin-open stdin.md RecoverBeforeFirstEdit",
            "edited 1",
            "reader-idle",
        ],
        home=h2,
        guard=g2,
    )
    # Process exited without closing the dirty stdin tab (simulating crash before first edit).
    # Verify recovery draft exists in g2/.drafts and restarting recovers exact bytes!
    drafts2 = list((g2 / ".drafts").glob("draft-*.smd"))
    assert len(drafts2) >= 1, "Expected recovery draft for nonempty stdin before first edit"
    out2 = g2 / "recovered-stdin.md"
    run_drive(
        d2,
        [
            "reader-idle",
            "source-bytes RecoverBeforeFirstEdit",
            f"panel {out2}",
            "menu 52",
            "reader-idle",
            "menu 7",
            "quit?",
        ],
        home=h2,
        guard=g2,
    )
    assert out2.read_bytes() == b"RecoverBeforeFirstEdit", out2.read_bytes()
    print("SAVE-183 passed: quit rejects stdin during settlement and retry is recoverable before first edit.", flush=True)

    # ------------------------------------------------------------------
    # 3. CLI-42, CLI-43, CLI-88, SAVE-89, CLI-146: Active --follow - stream
    #    is read-only and excluded from recovery; EOF unlocks it and writes its
    #    recovery draft at once, because no later edit is sure to come before a
    #    crash (the old app waited for that edit); post-EOF edits checkpoint &
    #    recover; stream can be saved after EOF.
    # ------------------------------------------------------------------
    d3 = root / "follow_stream"
    d3.mkdir()
    g3 = d3 / "guard"
    g3.mkdir()
    h3 = d3 / "home"
    h3.mkdir()
    (h3 / "config").write_text("autosave = false\n")
    # An active stream has one recovery draft, and EOF alone replaces it with one for the finished text (CLI-42, CLI-88, CLI-146)
    g3a = d3 / "guard3a"
    g3a.mkdir()
    h3a = d3 / "home3a"
    h3a.mkdir()
    (h3a / "config").write_text("autosave = false\n")
    marker_mid = d3 / "mid.png"
    done3a = g3a / ".writer-done"
    steps3a = d3 / "steps3a"
    steps3a.write_text("\n".join([
        "reader-idle",
        "feed 5 0",
        "review 1",
        "menu 51",
        "in-read",
        "stdin-recoverable 0",
        f"shot {marker_mid}",
        "wait-for-writer",
        "reader-idle",
        "feed 12 1",
        "review 0",
        "stdin-recoverable 1",
    ]))
    env3a = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h3a), SIMPLEMD_BLOOD_EDIT_ONLY=str(g3a), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps3a, "--follow", "-"], env=env3a, stdin=subprocess.PIPE, stderr=subprocess.PIPE) as p:
        p.stdin.write(b"Alpha")
        p.stdin.flush()
        until(p, marker_mid)
        end = time.monotonic() + 5
        while len(list((g3a / ".drafts").glob("draft-*.smd"))) != 1:
            assert time.monotonic() < end, "A running stream needs exactly one recovery draft."
            time.sleep(0.01)
        p.stdin.write(b"\n\nOmega")
        p.stdin.close()
        done3a.touch()
        assert p.wait(timeout=15) == 0, p.stderr.read().decode("utf-8", "replace")
    # The finished text has one draft, and it comes back whole.
    assert len(list((g3a / ".drafts").glob("draft-*.smd"))) == 1
    run_drive(d3, ["reader-idle", "source-bytes Alpha␊␊Omega", "edited 1"], home=h3a, guard=g3a)

    # Now verify post-EOF editing + saving (CLI-43)
    saved_stream = g3 / "stream-saved.md"
    run_drive(
        d3,
        [
            "reader-idle",
            "feed 12 1",
            "review 0",
            "stdin-recoverable 1",
            "menu 51",
            "writing-select 12 12",
            "type +post-eof",
            "source-bytes Alpha␊␊Omega+post-eof",
            "reader-idle",
            f"panel {saved_stream}",
            "menu 52",
            "reader-idle",
            "menu 7",
            "quit?",
        ],
        args=["--follow", "-"],
        stdin_bytes=b"Alpha\n\nOmega",
        home=h3,
        guard=g3,
    )
    assert saved_stream.read_bytes() == b"Alpha\n\nOmega+post-eof"

    # Also test post-EOF crash recovery after accepted edit (SAVE-89, CLI-88)
    g3b = d3 / "guard3b"
    g3b.mkdir()
    h3b = d3 / "home3b"
    h3b.mkdir()
    (h3b / "config").write_text("autosave = false\n")
    run_drive(
        d3,
        [
            "reader-idle",
            "feed 9 1",
            "review 0",
            "stdin-recoverable 1",
            "menu 51",
            "writing-select 9 9",
            "type !",
            "reader-idle",
        ],
        args=["--follow", "-"],
        stdin_bytes=b"StreamEnd",
        home=h3b,
        guard=g3b,
    )
    assert list((g3b / ".drafts").glob("draft-*.smd")), "Post-EOF accepted edit must checkpoint recovery journal"
    out3b = g3b / "recovered-stream.md"
    run_drive(
        d3,
        ["reader-idle", "source-bytes StreamEnd!", f"panel {out3b}", "menu 52", "reader-idle", "menu 7", "quit?"],
        home=h3b,
        guard=g3b,
    )
    assert out3b.read_bytes() == b"StreamEnd!"
    print("CLI-42, CLI-43, CLI-88, SAVE-89 & CLI-146 passed: an active stream has one recovery draft, EOF unlocks and leaves one, post-EOF edits recover & save.", flush=True)

    # ------------------------------------------------------------------
    # 4. CLI-17, TAB-70, TAB-73, TAB-90, OPEN-02: CLI missing-file bound
    #    drafts write nothing, omit folder siblings, reject intervening files,
    #    keep Finder opens separate, save exclusively to bound path, and
    #    replace only after explicit Save As confirmation.
    # ------------------------------------------------------------------
    d4 = root / "bound_drafts"
    d4.mkdir()
    g4 = d4 / "guard"
    g4.mkdir()
    h4 = d4 / "home"
    h4.mkdir()
    (h4 / "config").write_text("autosave = false\n")
    bound = g4 / "new-note.mdx"
    assert not bound.exists()
    marker_bound = d4 / "bound_ready.png"
    marker_finder = d4 / "finder_ready.png"
    done4 = g4 / ".writer-done"
    steps4 = d4 / "steps4"
    steps4.write_text("\n".join([
        "reader-idle",
        "menu 37",
        "choices",  # OPEN-02: bound draft has no folder siblings
        "writing-select 0 0",
        "type Draft content",
        "source-bytes Draft content",
        f"shot {marker_bound}",
        "wait-for-writer",
        # Intervening file now exists at `bound`: plain Save (menu 52) must reject without overwriting!
        "menu 52",
        "reader-idle",
        "edited 1",
        # Finder opens the real file at `bound`: must open as a SEPARATE tab (TAB-90)!
        f"open {bound}",
        "reader-idle",
        "menu 194",
        "choices new-note.mdx|new-note.mdx",
        "key 27 0",
        "source-bytes Intervening disk copy",
        "menu 101",  # close Finder tab, back to CLI bound draft
        "reader-idle",
        "source-bytes Draft content",
    ]))
    env4 = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h4), SIMPLEMD_BLOOD_EDIT_ONLY=str(g4), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps4, str(bound)], env=env4, stderr=subprocess.PIPE) as p:
        until(p, marker_bound)
        assert not bound.exists(), "TAB-70 / CLI-17: bound draft must write nothing to disk before Save"
        bound.write_bytes(b"Intervening disk copy")
        done4.touch()
        assert p.wait(timeout=15) == 0, p.stderr.read().decode("utf-8", "replace")
    assert bound.read_bytes() == b"Intervening disk copy", "TAB-70: plain Save must not overwrite intervening file"
    bound.unlink()
    for old_draft in (g4 / ".drafts").glob("draft-*.smd") if (g4 / ".drafts").exists() else []:
        old_draft.unlink()
    # Now with no intervening file, plain Save (menu 52) saves exclusively to bound path!
    run_drive(
        d4,
        [
            "reader-idle",
            "writing-select 0 0",
            "type Draft content",
            "menu 52",
            "reader-idle",
            "edited 0",
            "menu 7",
            "quit?",
        ],
        args=[str(bound)],
        home=h4,
        guard=g4,
    )
    assert bound.read_bytes() == b"Draft content", bound.read_bytes()

    # TAB-73: explicit Save As confirmation replaces intervening destination
    bound2 = g4 / "replace-target.md"
    marker_t73 = d4 / "t73.png"
    done4.unlink(missing_ok=True)
    steps73 = d4 / "steps73"
    steps73.write_text("\n".join([
        "reader-idle",
        "writing-select 0 0",
        "type Confirmed replacement",
        f"shot {marker_t73}",
        "wait-for-writer",
        "menu 52",
        "reader-idle",
        "edited 1",
        f"approved-panel {bound2}",
        "menu 53",
        "reader-idle",
        "edited 0",
        "menu 7",
        "quit?",
    ]))
    with subprocess.Popen([exe, "--headless-drive", steps73, str(bound2)], env=env4, stderr=subprocess.PIPE) as p:
        until(p, marker_t73)
        assert not bound2.exists()
        bound2.write_bytes(b"Intervening file")
        done4.touch()
        assert p.wait(timeout=15) == 0, p.stderr.read().decode("utf-8", "replace")
    assert bound2.read_bytes() == b"Confirmed replacement"
    print("CLI-17, TAB-70, TAB-73, TAB-90 & OPEN-02 passed: bound drafts write nothing, reject intervening files, stay separate from Finder opens, replace only on confirmed Save As.", flush=True)

    # ------------------------------------------------------------------
    # 5. CLI-95 & SAVE-147: Locked recovery draft cleanup failure is
    #    reported and quit still finishes cleanly (both normal multi-tab
    #    quit and --wait quit).
    # ------------------------------------------------------------------
    d5 = root / "locked_cleanup"
    d5.mkdir()
    g5 = d5 / "guard"
    g5.mkdir()
    h5 = d5 / "home"
    h5.mkdir()
    (h5 / "config").write_text("autosave = false\n")
    note5 = g5 / "Saved.md"
    note5.write_text("Before")
    peer5 = g5 / "Peer.md"
    peer5.write_text("Second tab")
    marker5 = d5 / "saved5.png"
    done5 = g5 / ".writer-done"
    steps5 = d5 / "steps5"
    steps5.write_text("\n".join([
        f"open {note5}",
        "reader-idle",
        "menu 51",
        "writing-select 0 0",
        "type After+",
        "menu 52",
        "reader-idle",
        "edited 0",
        f"open {peer5}",
        "reader-idle",
        f"shot {marker5}",
        "wait-for-writer",
        "menu 7",
        "quit?",
    ]))
    env5 = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h5), SIMPLEMD_BLOOD_EDIT_ONLY=str(g5), SIMPLEMD_BLOOD_DRAW="cpu")
    drafts5 = g5 / ".drafts"
    try:
        with subprocess.Popen([exe, "--headless-drive", steps5], env=env5, stderr=subprocess.PIPE) as p:
            until(p, marker5)
            assert note5.read_text() == "After+Before", note5.read_text()
            assert list(drafts5.glob("draft-*.smd"))
            drafts5.chmod(0o500)
            done5.touch()
            rc = p.wait(timeout=15)
            err5 = p.stderr.read().decode("utf-8", "replace")
            assert rc == 0 and "FAILED" not in err5, (rc, err5)
            assert "recovery" in err5.lower() or "clean up" in err5.lower(), err5
        assert note5.read_text() == "After+Before"
        # External edit writes newer text while stale recovery draft is still in .drafts.
        # Relaunching must NOT resurrect the stale journal over the newer disk text.
        note5.write_text("Newer external text")
        run_drive(
            d5,
            [f"open {note5}", "reader-idle", "source-bytes Newer external text", "host-count 1", "menu 7", "quit?"],
            home=h5,
            guard=g5,
        )
        assert note5.read_text() == "Newer external text"
        # Once .drafts is writable again, relaunch cleans up the retired stale draft silently.
        drafts5.chmod(0o700)
        run_drive(
            d5,
            [f"open {note5}", "reader-idle", "source-bytes Newer external text", "host-count 1", "menu 7", "quit?"],
            home=h5,
            guard=g5,
        )
        assert not list(drafts5.glob("draft-*.smd")), list(drafts5.glob("draft-*.smd"))
    finally:
        if drafts5.exists():
            drafts5.chmod(0o700)
    print("CLI-95 & SAVE-147 passed: locked recovery cleanup failure reported, quit finishes cleanly, and stale journal never resurrects over newer text.", flush=True)

    # ------------------------------------------------------------------
    # 6. CLI-29 & CLI-100: Multiple --wait callers survive Save As and
    #    complete only when the tab closes.
    # ------------------------------------------------------------------
    d6 = root / "wait_save_as"
    d6.mkdir()
    g6 = d6 / "guard"
    g6.mkdir()
    h6 = d6 / "home"
    h6.mkdir()
    (h6 / "config").write_text("autosave = false\n")
    note6 = g6 / "Orig.md"
    note6.write_text("Start")
    saved6 = g6 / "RenamedBySaveAs.md"
    marker6 = d6 / "savedas6.png"
    done6 = g6 / ".writer-done"
    steps6 = d6 / "steps6"
    steps6.write_text("\n".join([
        "wait-source",
        "writing-select 5 5",
        "type +End",
        f"panel {saved6}",
        "menu 53",
        "reader-idle",
        "edited 0",
        f"shot {marker6}",
        "wait-for-writer",
        "menu 101",
        "quit?",
    ]))
    env6 = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h6), SIMPLEMD_BLOOD_EDIT_ONLY=str(g6), SIMPLEMD_BLOOD_DRAW="cpu", SIMPLEMD_BLOOD_CALLER_TEST="1")
    peer_steps = d6 / "peer6"
    peer_steps.write_text("unexpected-second-reader\n")
    with subprocess.Popen([exe, "--headless-drive", steps6, "--wait", str(note6)], env=env6, stderr=subprocess.PIPE) as owner:
        until(owner, marker6)
        assert saved6.read_text() == "Start+End", saved6.read_text()
        # Start a second waiter on the original path (still held by owner across Save As!)
        peer = subprocess.Popen([exe, "--headless-drive", peer_steps, "--wait", str(note6)], env=env6, stderr=subprocess.PIPE)
        time.sleep(0.25)
        assert owner.poll() is None and peer.poll() is None
        done6.touch()
        assert peer.wait(timeout=10) == 0, peer.stderr.read().decode("utf-8", "replace")
        assert owner.wait(timeout=10) == 0, owner.stderr.read().decode("utf-8", "replace")
    print("CLI-29 & CLI-100 passed: multiple --wait callers survive headless Save As and finish on tab close.", flush=True)

    # ------------------------------------------------------------------
    # 7. Stdin NUL rejection, BOM-prefixed --follow - stream, and
    #    bound-draft parent folder replaced by a symlink between open & Save.
    # ------------------------------------------------------------------
    d7 = root / "stdin_bom_nul_and_draft_dir"
    d7.mkdir()
    h7 = d7 / "home"
    h7.mkdir()
    (h7 / "config").write_text("autosave = false\n")
    # Ordinary stdin with NUL byte must exit 1 with UTF-8 diagnostic.
    run_drive(d7, ["in-read"], args=["-"], stdin_bytes=b"hello\x00world", home=h7, guard=d7, expected_rc=1)
    # --follow - with NUL byte must exit 1 with UTF-8 error.
    run_drive(d7, ["reader-idle"], args=["--follow", "-"], stdin_bytes=b"hello\x00world", home=h7, guard=d7, expected_rc=1)
    # --follow - with UTF-8 BOM parses markdown against BOM-stripped document offsets cleanly.
    run_drive(
        d7,
        ["reader-idle", "feed 17 1", "at Heading", "at End", "review 0", "menu 7", "quit?"],
        args=["--follow", "-"],
        stdin_bytes=b"\xef\xbb\xbf# Heading\n\nEnd",
        home=h7,
        guard=d7,
    )
    # Bound draft whose parent folder is replaced by a symlink between open and Save must refuse plain Save.
    g7 = d7 / "guard"
    g7.mkdir()
    orig_dir = g7 / "orig"
    orig_dir.mkdir()
    other_dir = g7 / "other"
    other_dir.mkdir()
    bound7 = orig_dir / "draft.md"
    marker7 = d7 / "m7.png"
    done7 = g7 / ".writer-done"
    steps7 = d7 / "steps7"
    steps7.write_text("\n".join([
        "reader-idle",
        "writing-select 0 0",
        "type Secret",
        f"shot {marker7}",
        "wait-for-writer",
        "menu 52",
        "reader-idle",
        "edited 1",
    ]))
    env7 = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h7), SIMPLEMD_BLOOD_EDIT_ONLY=str(g7), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps7, str(bound7)], env=env7, stderr=subprocess.PIPE) as p:
        until(p, marker7)
        orig_dir.rename(g7 / "orig_moved")
        orig_dir.symlink_to(other_dir)
        done7.touch()
        assert p.wait(timeout=15) == 0, p.stderr.read().decode("utf-8", "replace")
    assert not (other_dir / "draft.md").exists(), "Bound draft followed swapped symlink parent folder!"
    print("Stdin NUL rejection, BOM-prefixed stream, and bound-draft swapped parent folder guard passed.", flush=True)
