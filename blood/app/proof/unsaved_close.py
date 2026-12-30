"""Headless proofs for closing unsaved notes without a file (untitled, typed stdin, bound draft).

Covers every requirement:
- Closing a tab or window with text asks "Save changes to “NAME”?" with Save (default), Don't Save, Cancel (Esc),
  also when autosave is on.
- Don't Save deletes its recovery file only after the click and only then; if deletion fails, the note must not
  come back over anything and the reason is shown.
- Save on a bound draft writes that file and still refuses a file that appeared meanwhile; on others it opens
  Save As; if saving fails or is cancelled the tab stays.
- An empty note closes without a question.
- Closing several tabs at once asks one after the other, Cancel stops the rest.
- Quitting the app never asks: it keeps the text and brings it back.
- Native dialog contracts match on Mac, Linux and Windows.
"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
repo_blood = Path(__file__).resolve().parents[2]
is_windows = sys.platform == "win32"


def pstr(p):
    return p.as_posix() if is_windows else str(p)


def run_drive(root, actions, args=(), stdin_bytes=b"", autosave=True, home=None, guard=None, expected_rc=0):
    h = home or (root / f"home_{time.monotonic_ns()}")
    h.mkdir(parents=True, exist_ok=True)
    if not (h / "config").exists():
        (h / "config").write_text(f"autosave = {'true' if autosave else 'false'}\n", encoding="utf-8")
    g = guard or root
    steps = root / f"steps_{time.monotonic_ns()}"
    steps.write_text("\n".join(actions) + "\n", encoding="utf-8")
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
        timeout=25,
    )
    err = res.stderr.decode("utf-8", "replace")
    assert res.returncode == expected_rc and "FAILED" not in err, (expected_rc, res.returncode, err[-1000:])
    return err


def read_drafts(guard):
    out = []
    drafts_dir = guard / ".drafts"
    if not drafts_dir.exists():
        return out
    for log in sorted(drafts_dir.glob("draft-*.smd")):
        with tempfile.TemporaryDirectory() as tmp:
            alone = Path(tmp) / "session-proof"
            (alone / ".drafts").mkdir(parents=True, mode=0o700)
            alone.chmod(0o700)
            (alone / ".drafts").chmod(0o700)
            shutil.copy2(log, alone / ".drafts" / log.name)
            env = dict(os.environ, SIMPLEMD_BLOOD_EDIT_ONLY=str(alone), SIMPLEMD_BLOOD_HOME=str(alone / "home"))
            out.append(subprocess.check_output([exe, "--journal-read"], env=env, timeout=10))
    return sorted(out)


def until(proc, path, timeout=8.0):
    end = time.monotonic() + timeout
    while not path.exists():
        assert proc.poll() is None, proc.stderr.read().decode("utf-8", "replace")
        assert time.monotonic() < end, f"timed out waiting for {path}"
        time.sleep(0.01)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()

    # ------------------------------------------------------------------
    # 1. Untitled note with text, autosave ON and OFF:
    #    - Close tab asks "Save changes to “Untitled”?"
    #    - Cancel keeps tab and recovery file
    #    - Save with cancelled Save As keeps tab and recovery file
    #    - Save with chosen Save As writes file, closes tab, removes recovery file
    #    - Close window with Don't Save removes recovery file only after click
    # ------------------------------------------------------------------
    for autosave in (True, False):
        d1 = root / f"untitled_{autosave}"
        g1 = d1 / "guard"
        g1.mkdir(parents=True)
        h1 = d1 / "home"
        saved_as = g1 / "saved-untitled.md"
        run_drive(
            d1,
            [
                "menu 3",  # New Tab (Untitled)
                "reader-idle",
                "type Hello untitled",
                "reader-idle",
                # Cancel keeps tab open
                "close-choice cancel",
                "menu 101",
                "reader-idle",
                "close-asked Save changes to “Untitled”?",
                "tab-count 2",
                "source-bytes Hello untitled",
                # Save with cancelled Save As (empty panel) keeps tab open
                "close-choice save",
                "menu 101",
                "reader-idle",
                "close-asked Save changes to “Untitled”?",
                "tab-count 2",
                "source-bytes Hello untitled",
                # Save with valid Save As writes file and closes tab
                "close-choice save",
                f"panel {pstr(saved_as)}",
                "menu 101",
                "reader-idle",
                "close-asked Save changes to “Untitled”?",
                "tab-count 1",
                "menu 7",
                "quit?",
            ],
            autosave=autosave,
            home=h1,
            guard=g1,
        )
        assert saved_as.read_bytes() == b"Hello untitled", saved_as.read_bytes()
        assert read_drafts(g1) == [], read_drafts(g1)

        # Save As to a read-only folder fails on disk -> tab MUST stay open! (POSIX chmod)
        if not is_windows:
            d1f = root / f"untitled_save_fail_{autosave}"
            g1f = d1f / "guard"
            ro_dir = g1f / "readonly"
            ro_dir.mkdir(parents=True)
            ro_target = ro_dir / "blocked.md"
            ro_dir.chmod(0o500)
            try:
                run_drive(
                    d1f,
                    [
                        "menu 3",
                        "reader-idle",
                        "type Must survive failed Save As",
                        "reader-idle",
                        "close-choice save",
                        f"panel {pstr(ro_target)}",
                        "menu 101",
                        "reader-idle",
                        "close-asked Save changes to “Untitled”?|Could not save “Untitled”: The file or folder is read-only. Use Save As.",
                        "tab-count 2",
                        "source-bytes Must survive failed Save As",
                    ],
                    autosave=autosave,
                    home=d1f / "home",
                    guard=g1f,
                )
                assert not ro_target.exists()
                assert read_drafts(g1f) == [b"Must survive failed Save As"], read_drafts(g1f)
            finally:
                ro_dir.chmod(0o700)

        # Close window + Don't Save deletes recovery file only after click
        d1b = root / f"untitled_discard_{autosave}"
        g1b = d1b / "guard"
        g1b.mkdir(parents=True)
        h1b = d1b / "home"
        h1b.mkdir(parents=True)
        (h1b / "config").write_text(f"autosave = {'true' if autosave else 'false'}\n", encoding="utf-8")
        marker = d1b / "before_click.png"
        done = g1b / ".writer-done"
        steps = d1b / "steps"
        steps.write_text("\n".join([
            "menu 3",
            "reader-idle",
            "type Discard me on close window",
            "reader-idle",
            f"shot {pstr(marker)}",
            "wait-for-writer",
            "close-choice discard",
            "close-window",
            "reader-idle",
            "close-asked Save changes to “Untitled”?",
            "tab-count 0",
            "menu 7",
            "quit?",
        ]) + "\n", encoding="utf-8")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h1b), SIMPLEMD_BLOOD_EDIT_ONLY=str(g1b), SIMPLEMD_BLOOD_DRAW="cpu")
        with subprocess.Popen([exe, "--headless-drive", steps], env=env, stderr=subprocess.PIPE) as p:
            until(p, marker)
            # Recovery file MUST still exist before the click!
            assert read_drafts(g1b) == [b"Discard me on close window"], read_drafts(g1b)
            done.touch()
            rc = p.wait(timeout=20)
            err = p.stderr.read().decode("utf-8", "replace")
            assert rc == 0 and "FAILED" not in err, (rc, err[-800:])
        # Recovery file MUST be deleted after Don't Save click!
        assert read_drafts(g1b) == [], read_drafts(g1b)
    print("1. Untitled close (autosave on/off, Save/Cancel/Save-As-cancel/Don't Save, tab & window) passed.", flush=True)

    # ------------------------------------------------------------------
    # 2. Typed stdin with text, autosave ON:
    #    - Asks "Save changes to “NAME”?"
    #    - Cancel and cancelled Save As keep tab
    #    - Save via Save As writes file and closes tab
    #    - Don't Save deletes recovery file and closes tab
    # ------------------------------------------------------------------
    d2 = root / "stdin_close"
    g2 = d2 / "guard"
    g2.mkdir(parents=True)
    out2 = g2 / "piped-saved.md"
    run_drive(
        d2,
        [
            "reader-idle",
            "close-choice cancel",
            "menu 101",
            "reader-idle",
            "close-asked Save changes to “piped.md”?",
            "tab-count 1",
            "close-choice save",
            "menu 101",
            "reader-idle",
            "close-asked Save changes to “piped.md”?",
            "tab-count 1",
            "close-choice save",
            f"panel {pstr(out2)}",
            "menu 101",
            "reader-idle",
            "close-asked Save changes to “piped.md”?",
            "tab-count 0",
            "menu 7",
            "quit?",
        ],
        args=["--stdin-name", "piped.md", "-"],
        stdin_bytes=b"Piped text",
        autosave=True,
        guard=g2,
    )
    assert out2.read_bytes() == b"Piped text"
    assert read_drafts(g2) == []

    d2b = root / "stdin_discard"
    g2b = d2b / "guard"
    g2b.mkdir(parents=True)
    run_drive(
        d2b,
        [
            "reader-idle",
            "menu 51",
            "writing-select 0 0",
            "type Edited: ",
            "reader-idle",
            "close-choice discard",
            "close-window",
            "reader-idle",
            "close-asked Save changes to “stdin.md”?",
            "tab-count 0",
            "menu 7",
            "quit?",
        ],
        args=["-"],
        stdin_bytes=b"stdin body",
        autosave=True,
        guard=g2b,
    )
    assert read_drafts(g2b) == []
    print("2. Typed stdin close (Save, Save As cancel, Cancel, Don't Save, autosave on) passed.", flush=True)

    # A finished stream is the only copy of its text: close asks and quit keeps it.
    d2c = root / "stream_close"
    g2c = d2c / "guard"
    g2c.mkdir(parents=True)
    out2c = g2c / "stream-saved.md"
    run_drive(
        d2c,
        [
            "reader-idle",
            "feed 11 1",
            "close-choice cancel",
            "menu 101",
            "reader-idle",
            "close-asked Save changes to “stdin.md”?",
            "tab-count 1",
            "source-bytes Stream body",
            "close-choice save",
            f"panel {pstr(out2c)}",
            "menu 101",
            "reader-idle",
            "close-asked Save changes to “stdin.md”?",
            "tab-count 0",
        ],
        args=["--follow", "-"],
        stdin_bytes=b"Stream body",
        guard=g2c,
    )
    assert out2c.read_bytes() == b"Stream body"
    assert read_drafts(g2c) == []
    g2d = d2c / "guard-quit"
    g2d.mkdir()
    run_drive(
        d2c,
        ["reader-idle", "feed 11 1", "menu 7", "close-asked", "quit?"],
        args=["--follow", "-"],
        stdin_bytes=b"Stream body",
        guard=g2d,
    )
    assert read_drafts(g2d) == [b"Stream body"], read_drafts(g2d)
    print("2b. A finished stream asks on close and is kept on quit.", flush=True)

    # ------------------------------------------------------------------
    # 3. Bound draft to a file that doesn't exist, autosave ON:
    #    - Asks "Save changes to “new-draft.md”?"
    #    - Save refuses a file that appeared meanwhile and keeps the tab
    #    - Save writes the bound file once target is free and closes the tab
    #    - Don't Save removes recovery file and does not create the file
    # ------------------------------------------------------------------
    d3 = root / "bound_close"
    g3 = d3 / "guard"
    g3.mkdir(parents=True)
    h3 = d3 / "home"
    h3.mkdir(parents=True)
    (h3 / "config").write_text("autosave = true\n", encoding="utf-8")
    bound = g3 / "new-draft.md"
    marker3 = d3 / "m3.png"
    done3 = g3 / ".writer-done"
    steps3 = d3 / "steps3"
    steps3.write_text("\n".join([
        "reader-idle",
        "writing-select 0 0",
        "type Bound text",
        "reader-idle",
        f"shot {pstr(marker3)}",
        "wait-for-writer",
        # Intervening file now exists at `bound`: Save must refuse and tab must stay open!
        "close-choice save",
        "menu 101",
        "reader-idle",
        "close-asked Save changes to “new-draft.md”?|Could not save “new-draft.md”: That name is taken. Choose another name.",
        "tab-count 1",
        "source-bytes Bound text",
    ]) + "\n", encoding="utf-8")
    env3 = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h3), SIMPLEMD_BLOOD_EDIT_ONLY=str(g3), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps3, str(bound)], env=env3, stderr=subprocess.PIPE) as p:
        until(p, marker3)
        assert not bound.exists()
        bound.write_bytes(b"Appeared meanwhile")
        done3.touch()
        rc = p.wait(timeout=20)
        err = p.stderr.read().decode("utf-8", "replace")
        assert rc == 0 and "FAILED" not in err, (rc, err[-800:])
    assert bound.read_bytes() == b"Appeared meanwhile", "Save overwrote intervening file!"
    bound.unlink()
    for log in (g3 / ".drafts").glob("draft-*.smd"):
        log.unlink()

    # Now Save succeeds when no intervening file exists, writes bound path and closes tab
    run_drive(
        d3,
        [
            "reader-idle",
            "writing-select 0 0",
            "type Bound saved cleanly",
            "reader-idle",
            "close-choice save",
            "menu 101",
            "reader-idle",
            "close-asked Save changes to “new-draft.md”?",
            "tab-count 0",
            "menu 7",
            "quit?",
        ],
        args=[str(bound)],
        autosave=True,
        home=d3 / "h3b",
        guard=g3,
    )
    assert bound.read_bytes() == b"Bound saved cleanly"
    assert read_drafts(g3) == []

    # Bound draft Don't Save: deletes recovery file, leaves path non-existent
    bound_drop = g3 / "drop-draft.md"
    run_drive(
        d3,
        [
            "reader-idle",
            "writing-select 0 0",
            "type Drop bound text",
            "reader-idle",
            "close-choice discard",
            "menu 101",
            "reader-idle",
            "close-asked Save changes to “drop-draft.md”?",
            "tab-count 0",
            "menu 7",
            "quit?",
        ],
        args=[str(bound_drop)],
        autosave=True,
        home=d3 / "h3c",
        guard=g3,
    )
    assert not bound_drop.exists()
    assert read_drafts(g3) == []
    print("3. Bound draft close (intervening file refused, Save writes bound path, Don't Save) passed.", flush=True)

    # ------------------------------------------------------------------
    # 4. Don't Save when recovery deletion fails (.drafts locked 0500, POSIX):
    #    - Reason is shown
    #    - Note does not come back over anything on relaunch
    #    - Stale draft is removed once .drafts becomes writable again
    # ------------------------------------------------------------------
    if not is_windows:
        d4 = root / "discard_fail"
        g4 = d4 / "guard"
        g4.mkdir(parents=True)
        h4 = d4 / "home"
        h4.mkdir(parents=True)
        (h4 / "config").write_text("autosave = true\n", encoding="utf-8")
        peer4 = g4 / "Peer.md"
        peer4.write_text("Peer content", encoding="utf-8")
        marker4 = d4 / "m4.png"
        done4 = g4 / ".writer-done"
        steps4 = d4 / "steps4"
        steps4.write_text("\n".join([
            f"open {pstr(peer4)}",
            "reader-idle",
            "menu 3",
            "reader-idle",
            "type Never resurrect this discarded text",
            "reader-idle",
            f"shot {pstr(marker4)}",
            "wait-for-writer",
            "close-choice discard",
            "menu 101",
            "reader-idle",
            "close-asked Save changes to “Untitled”?",
            "tab-count 1",
            "cleanup-error-contains recovery draft",
            "menu 7",
            "quit?",
        ]) + "\n", encoding="utf-8")
        env4 = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h4), SIMPLEMD_BLOOD_EDIT_ONLY=str(g4), SIMPLEMD_BLOOD_DRAW="cpu")
        drafts4 = g4 / ".drafts"
        try:
            with subprocess.Popen([exe, "--headless-drive", steps4], env=env4, stderr=subprocess.PIPE) as p:
                until(p, marker4)
                assert list(drafts4.glob("draft-*.smd"))
                drafts4.chmod(0o500)
                done4.touch()
                rc = p.wait(timeout=20)
                err4 = p.stderr.read().decode("utf-8", "replace")
                assert rc == 0 and "FAILED" not in err4, (rc, err4[-800:])
                assert "recovery draft" in err4.lower(), err4[-800:]
            # Relaunch while .drafts is still locked: discarded note MUST NOT come back!
            run_drive(
                d4,
                [f"open {pstr(peer4)}", "reader-idle", "tab-count 1", "source-bytes Peer content", "menu 7", "quit?"],
                autosave=True,
                home=h4,
                guard=g4,
            )
            # Unlock .drafts and relaunch: retired stale draft is cleaned up automatically.
            drafts4.chmod(0o700)
            run_drive(
                d4,
                [f"open {pstr(peer4)}", "reader-idle", "tab-count 1", "source-bytes Peer content", "menu 7", "quit?"],
                autosave=True,
                home=h4,
                guard=g4,
            )
            assert not list(drafts4.glob("draft-*.smd")), list(drafts4.glob("draft-*.smd"))
        finally:
            if drafts4.exists():
                drafts4.chmod(0o700)
    print("4. Don't Save deletion failure shows reason and never resurrects discarded draft.", flush=True)

    # ------------------------------------------------------------------
    # 5. Empty notes close without a question (untitled, typed-then-cleared,
    #    empty stdin, empty bound draft, typed-then-cleared bound draft).
    # ------------------------------------------------------------------
    d5 = root / "empty_notes"
    g5 = d5 / "guard"
    g5.mkdir(parents=True)
    empty_bound = g5 / "empty-bound.md"
    cleared_bound = g5 / "cleared-bound.md"
    run_drive(
        d5,
        [
            # Fresh empty untitled tab
            "menu 3",
            "reader-idle",
            "menu 101",
            "reader-idle",
            "close-asked",
            # Typed then cleared untitled tab
            "menu 3",
            "reader-idle",
            "type temp",
            "reader-idle",
            "writing-select 0 4",
            "key 127 0",
            "reader-idle",
            "menu 101",
            "reader-idle",
            "close-asked",
            # Empty bound draft
            f"draft-open {pstr(empty_bound)}",
            "reader-idle",
            "menu 101",
            "reader-idle",
            "close-asked",
            # Typed then cleared bound draft
            f"draft-open {pstr(cleared_bound)}",
            "reader-idle",
            "type x",
            "reader-idle",
            "writing-select 0 1",
            "key 127 0",
            "reader-idle",
            "menu 101",
            "reader-idle",
            "close-asked",
            "tab-count 1",
            "menu 7",
            "quit?",
        ],
        autosave=True,
        guard=g5,
    )
    assert not empty_bound.exists() and not cleared_bound.exists()
    assert read_drafts(g5) == [], read_drafts(g5)

    # Empty ordinary stdin closes without a question
    run_drive(
        d5,
        ["reader-idle", "menu 101", "reader-idle", "close-asked", "tab-count 0", "menu 7", "quit?"],
        args=["-"],
        stdin_bytes=b"",
        autosave=True,
        guard=g5,
    )
    assert read_drafts(g5) == [], read_drafts(g5)
    print("5. Empty notes (fresh, cleared, empty stdin, bound drafts) close without a question.", flush=True)

    # ------------------------------------------------------------------
    # 6. Closing several tabs at once asks one after the other; Cancel
    #    stops the rest (Close Window, Close Other Tabs, and Save-As cancel).
    # ------------------------------------------------------------------
    d6 = root / "multi_tab_close"
    g6 = d6 / "guard"
    g6.mkdir(parents=True)
    b2 = g6 / "two.md"
    b3 = g6 / "three.md"
    run_drive(
        d6,
        [
            # Replace welcome with 3 unsaved notes in one window: Untitled, two.md, three.md
            "menu 3",
            "reader-idle",
            "type first-body",
            f"draft-open {pstr(b2)}",
            "reader-idle",
            "type second-body",
            f"draft-open {pstr(b3)}",
            "reader-idle",
            "type third-body",
            "reader-idle",
            "tab-count 4",
            # Close Window: tab 0 is empty welcome (closes), tab 1 is Untitled (discard),
            # tab 2 is two.md (cancel -> stops before asking three.md!).
            "close-choice discard cancel",
            "close-window",
            "reader-idle",
            "close-asked Save changes to “Untitled”?|Save changes to “two.md”?",
            "tab-count 2",
            # Now test Save on two.md (succeeds) then Cancel on three.md
            "close-choice save cancel",
            "close-window",
            "reader-idle",
            "close-asked Save changes to “two.md”?|Save changes to “three.md”?",
            "tab-count 1",
            # Now test Save on three.md (succeeds) -> window closes completely
            "close-choice save",
            "close-window",
            "reader-idle",
            "close-asked Save changes to “three.md”?",
            "tab-count 0",
            "menu 7",
            "quit?",
        ],
        autosave=True,
        guard=g6,
    )
    assert b2.read_bytes() == b"second-body"
    assert b3.read_bytes() == b"third-body"
    assert read_drafts(g6) == [], read_drafts(g6)

    # Close Other Tabs (menu 184) asks one after the other and Cancel stops the rest
    d6b = root / "close_others"
    g6b = d6b / "guard"
    g6b.mkdir(parents=True)
    keep_file = g6b / "Keep.md"
    keep_file.write_text("keep")
    o1 = g6b / "other1.md"
    o2 = g6b / "other2.md"
    run_drive(
        d6b,
        [
            f"draft-open {pstr(o1)}",
            "reader-idle",
            "type alpha",
            f"draft-open {pstr(o2)}",
            "reader-idle",
            "type beta",
            f"open {pstr(keep_file)}",
            "reader-idle",
            "close-choice cancel",
            "menu 184",  # Close Other Tabs (keeps Keep.md)
            "reader-idle",
            "close-asked Save changes to “other1.md”?",
            # other1.md cancelled -> other2.md was never asked and both stay!
            "tab-count 3",
            f"open {pstr(keep_file)}",
            "reader-idle",
            "close-choice discard discard",
            "menu 184",
            "reader-idle",
            "close-asked Save changes to “other1.md”?|Save changes to “other2.md”?",
            "tab-count 1",
            "menu 7",
            "quit?",
        ],
        autosave=True,
        guard=g6b,
    )
    assert not o1.exists() and not o2.exists()
    assert read_drafts(g6b) == [], read_drafts(g6b)
    print("6. Closing several tabs at once asks sequentially and Cancel stops the rest.", flush=True)

    # ------------------------------------------------------------------
    # 7. Quitting the app NEVER asks (both autosave ON and OFF);
    #    keeps the text and brings it back on relaunch.
    # ------------------------------------------------------------------
    for autosave in (True, False):
        d7 = root / f"quit_keeps_{autosave}"
        g7 = d7 / "guard"
        g7.mkdir(parents=True)
        h7 = d7 / "home"
        b7 = g7 / "unsaved-bound.md"
        run_drive(
            d7,
            [
                "menu 3",
                "reader-idle",
                "type Keep untitled on quit",
                "stdin-open stdin.md Keep stdin on quit",
                f"draft-open {pstr(b7)}",
                "reader-idle",
                "type Keep bound on quit",
                "reader-idle",
                "menu 7",
                "close-asked",
                "quit?",
            ],
            autosave=autosave,
            home=h7,
            guard=g7,
        )
        assert not b7.exists()
        assert read_drafts(g7) == [
            b"Keep bound on quit",
            b"Keep stdin on quit",
            b"Keep untitled on quit",
        ], read_drafts(g7)
        # Relaunch brings all three drafts back without losing a byte.
        run_drive(
            d7,
            [
                "reader-idle",
                "tab-count 3",
                "close-asked",
                "menu 7",
                "close-asked",
                "quit?",
            ],
            autosave=autosave,
            home=h7,
            guard=g7,
        )
    print("7. Quitting never asks (autosave on/off), keeps all drafts, and brings them back.", flush=True)

    # A quit that one note calls off leaves the other unsaved notes on screen.
    if not is_windows:
        d7b = root / "quit_called_off"
        g7b = d7b / "guard"
        ro7 = g7b / "readonly"
        ro7.mkdir(parents=True)
        ro7.chmod(0o500)
        try:
            run_drive(
                d7b,
                [
                    "menu 3",
                    "reader-idle",
                    "type first note",
                    "reader-idle",
                    "menu 3",
                    "reader-idle",
                    "type second note",
                    "reader-idle",
                    f"panel {pstr(ro7 / 'blocked.md')}",
                    "menu 53",
                    "reader-idle",
                    "menu 7",
                    "reader-idle",
                    "close-asked Could not save “Untitled”: The file or folder is read-only. Use Save As.",
                    "tab-count 2",
                ],
                guard=g7b,
            )
        finally:
            ro7.chmod(0o700)
        assert read_drafts(g7b) == [b"first note", b"second note"], read_drafts(g7b)
    print("7b. A quit that is called off keeps every unsaved note open.", flush=True)

    # The first note has already given up its journal when the second one calls the quit off.
    # It must close and come back later. Left open, new typing in it would have no recovery copy.
    if not is_windows:
        d7c = root / "quit_after_seal"
        g7c = d7c / "guard"
        h7c = d7c / "home"
        g7c.mkdir(parents=True)
        h7c.mkdir()
        (h7c / "config").write_text("autosave = true\n", encoding="utf-8")
        marker7c = d7c / "m7c.png"
        steps7c = d7c / "steps7c"
        steps7c.write_text("\n".join([
            "menu 3",
            "reader-idle",
            "type first note",
            "reader-idle",
            "menu 3",
            "reader-idle",
            "type x",
            "key 127",
            "source-bytes ",
            "reader-idle",
            f"shot {pstr(marker7c)}",
            "wait-for-writer",
            "menu 7",
            "reader-idle",
            "tab-count 1",
            "source-bytes ",
        ]) + "\n", encoding="utf-8")
        drafts7c = g7c / ".drafts"
        env7c = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h7c), SIMPLEMD_BLOOD_EDIT_ONLY=str(g7c), SIMPLEMD_BLOOD_DRAW="cpu")
        try:
            with subprocess.Popen([exe, "--headless-drive", steps7c], env=env7c, stderr=subprocess.PIPE) as p:
                until(p, marker7c)
                drafts7c.chmod(0o500)
                h7c.chmod(0o500)
                (g7c / ".writer-done").touch()
                rc = p.wait(timeout=20)
                err7c = p.stderr.read().decode("utf-8", "replace")
                assert rc == 0 and "FAILED" not in err7c, (rc, err7c[-800:])
        finally:
            drafts7c.chmod(0o700)
            h7c.chmod(0o700)
        assert b"first note" in read_drafts(g7c), read_drafts(g7c)
    print("7c. A note that already closed its journal is never left open for typing.", flush=True)

    # ------------------------------------------------------------------
    # 8. Cross-platform dialog contract check (Mac, Linux, Windows).
    # ------------------------------------------------------------------
    mac_src = (repo_blood / "app/native/settings.inc").read_text(encoding="utf-8")
    assert 'Save changes to “%@”?' in mac_src
    assert '[alert addButtonWithTitle:@"Save"].keyEquivalent = @"\\r"' in mac_src
    assert '[alert addButtonWithTitle:@"Cancel"].keyEquivalent = @"\\033"' in mac_src
    assert '[alert addButtonWithTitle:@"Don\'t Save"]' in mac_src

    lin_src = (repo_blood / "app/linux/saving.inc").read_text(encoding="utf-8")
    assert 'Save changes to \\xe2\\x80\\x9c%s\\xe2\\x80\\x9d?' in lin_src
    assert '"_Don\'t Save", 2, "_Cancel", 0, "_Save", 1' in lin_src
    assert 'gtk_dialog_set_default_response(GTK_DIALOG(alert), 1)' in lin_src

    win_src = (repo_blood / "app/windows/saving.inc").read_text(encoding="utf-8")
    assert 'L"Save changes to \\u201C"' in win_src
    assert 'TaskDialogIndirect' in win_src
    assert 'TDF_ALLOW_DIALOG_CANCELLATION' in win_src
    assert 'L"&Save"' in win_src and 'L"Do&n\'t Save"' in win_src
    assert 'cfg.nDefaultButton = 101' in win_src

    win_manifest = (repo_blood / "windows/app.manifest").read_text(encoding="utf-8")
    assert 'Microsoft.Windows.Common-Controls' in win_manifest
    print("8. Mac, Linux, and Windows native close dialog contracts verified.", flush=True)

print("ALL unsaved_close proofs passed.", flush=True)
