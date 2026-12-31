"""Headless proofs for SAVE-36/37/78/98/143/163/176/184/225, TAB-126, and CLIP-52."""
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
import zlib

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()


def tiny_png():
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def run_drive(root, actions, args=(), autosave=False, home=None, guard=None):
    h = home or (root / "home")
    h.mkdir(parents=True, exist_ok=True)
    if not (h / "config").exists():
        (h / "config").write_text(f"autosave = {'true' if autosave else 'false'}\n")
    g = guard or root
    steps = root / f"steps_{time.monotonic_ns()}"
    steps.write_text("\n".join(actions) + "\n")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h), SIMPLEMD_BLOOD_EDIT_ONLY=str(g), SIMPLEMD_BLOOD_DRAW="cpu")
    res = subprocess.run([exe, "--headless-drive", steps, *args], env=env, capture_output=True, timeout=20)
    err = res.stderr.decode("utf-8", "replace")
    assert res.returncode == 0 and "FAILED" not in err, (res.returncode, err[-800:])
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
    # 1. SAVE-36, SAVE-37, SAVE-225: Move retains pin and scroll position,
    #    rejects open destination tab, rejects existing Duplicate target,
    #    and warns about relative links/images when moving to another folder.
    # ------------------------------------------------------------------
    d1 = root / "move_pin_scroll"
    d1.mkdir()
    sub = d1 / "moved_dir"
    sub.mkdir()
    a = d1 / "Alpha.md"
    body = "# Top\n\n![Pic](pic.png)\n\n" + "".join(f"Paragraph {i} unique token P{i}END.\n\n" for i in range(60))
    a.write_text(body)
    b = d1 / "Beta.md"
    b.write_text("# Beta\n")
    dest = sub / "AlphaMoved.md"
    h1 = d1 / "home"
    run_drive(
        d1,
        [
            f"open {a}",
            f"open {b}",
            "reader-idle",
            "menu 103",  # switch back to Alpha
            "reader-idle",
            "menu 39",   # Pin Alpha
            "scroll -1200",
            "off-page P0END",
            # Duplicate to existing Beta rejected (SAVE-225)
            f"approved-panel {b}",
            "menu 74",
            "notice-is Choose a new name.",
            # Move to open tab Beta rejected (SAVE-225)
            f"panel {b}",
            "menu 75",
            "notice-is Close the destination tab before moving.",
            # Move to another folder succeeds, warns about relative image, keeps pin & scroll (SAVE-36/37/225)
            f"panel {dest}",
            "menu 75",
            "reader-idle",
            "notice-is Check relative links and images in the new folder.",
            "off-page P0END",
            "menu 7",
            "quit?",
        ],
        home=h1,
        guard=d1,
    )
    assert dest.exists() and not a.exists()
    st1 = (h1 / "state").read_text()
    assert f"pin = {dest}" in st1 and f"pin = {a}" not in st1, st1
    print("SAVE-36, SAVE-37 & SAVE-225 passed: pin, scroll, open-tab Move rejection, Duplicate target check and relative-link warning.", flush=True)

    # ------------------------------------------------------------------
    # 2. SAVE-78, TAB-126 & SAVE-163: Dirty/explicit conflict reload starts
    #    no watch highlights; palette puts open tabs first then conflict banner
    #    actions with "This file" hint; conflict blocks close and Save As
    #    protects both the original and symlink aliases while allowing a new path.
    # ------------------------------------------------------------------
    d2 = root / "conflict_all"
    d2.mkdir()
    g2 = d2 / "guard"
    g2.mkdir()
    h2 = d2 / "home"
    h2.mkdir()
    (h2 / "config").write_text("autosave = false\n")
    note2 = g2 / "Conflict.md"
    note2.write_text("Base line\n")
    alias2 = g2 / "Alias.md"
    alias2.symlink_to(note2)
    peer2 = g2 / "Other.md"
    peer2.write_text("Other\n")
    safe_copy = g2 / "SafeCopy.md"
    marker2 = d2 / "dirty2.png"
    done2 = g2 / ".writer-done"
    steps2 = d2 / "steps2"
    steps2.write_text("\n".join([
        f"open {peer2}",
        f"open {note2}",
        "reader-idle",
        "menu 51",
        "writing-select 0 0",
        "type Local+",
        f"shot {marker2}",
        "wait-for-writer",
        "reader-idle",
        "reader-idle",
        # TAB-126: palette puts open tabs first (2 tabs), then conflict banner action with "This file" hint
        "menu 36",
        "palette-banner 2 Compare Versions…",
        "key 27 0",
        # SAVE-163: disk conflict blocks close
        "menu 101",
        "reader-idle",
        "source-bytes Local+Base line␊",
        # SAVE-163: Save As to original path or symlink alias is rejected (protects original!)
        f"approved-panel {note2}",
        "menu 53",
        "reader-idle",
        "notice-is Choose a different file.",
        f"approved-panel {alias2}",
        "menu 53",
        "reader-idle",
        "notice-is Choose an unlinked file in the editing folder.",
        # SAVE-163: Save As to a new path succeeds without touching original
        f"panel {safe_copy}",
        "menu 53",
        "reader-idle",
        "menu 7",
        "quit?",
    ]))
    env2 = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h2), SIMPLEMD_BLOOD_EDIT_ONLY=str(g2), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps2], env=env2, stderr=subprocess.PIPE) as p:
        until(p, marker2)
        note2.write_text("External disk edit\n")
        done2.touch()
        assert p.wait(timeout=15) == 0, p.stderr.read().decode("utf-8", "replace")
    assert note2.read_text() == "External disk edit\n"
    assert safe_copy.read_text() == "Local+Base line\n"

    # SAVE-78: Explicit conflict reload (Use Disk, menu 61) starts ZERO watch highlights!
    g2b = d2 / "guard2b"
    g2b.mkdir()
    h2b = d2 / "home2b"
    h2b.mkdir()
    (h2b / "config").write_text("autosave = false\n")
    note2b = g2b / "Reload.md"
    note2b.write_text("First version\n")
    marker2b = d2 / "dirty2b.png"
    done2b = g2b / ".writer-done"
    steps2b = d2 / "steps2b"
    steps2b.write_text("\n".join([
        f"open {note2b}",
        "reader-idle",
        "menu 51",
        "writing-select 0 0",
        "type Local+",
        f"shot {marker2b}",
        "wait-for-writer",
        "reader-idle",
        "reader-idle",
        "menu 61",  # Use Disk Version (explicit conflict reload)
        "reader-idle",
        "menu 50",  # toggle back to Read mode
        "in-read",
        "reader-idle",
        "changes-count 0",
        "menu 7",
        "quit?",
    ]))
    env2b = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h2b), SIMPLEMD_BLOOD_EDIT_ONLY=str(g2b), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps2b], env=env2b, stderr=subprocess.PIPE) as p:
        until(p, marker2b)
        note2b.write_text("Disk replacement\n")
        done2b.touch()
        assert p.wait(timeout=15) == 0, p.stderr.read().decode("utf-8", "replace")
    print("SAVE-78, SAVE-163 & TAB-126 passed: conflict reload has zero highlights, conflict Save As protects original & symlink, palette shows conflict banner actions.", flush=True)

    # ------------------------------------------------------------------
    # 3. SAVE-143: Clean document with pending image insertion stays open.
    # ------------------------------------------------------------------
    d3 = root / "pending_image"
    d3.mkdir()
    g3 = d3 / "guard"
    g3.mkdir()
    note3 = g3 / "Clean.md"
    note3.write_text("Hello\n")
    img3 = g3 / "sample.png"
    img3.write_bytes(tiny_png())
    run_drive(
        d3,
        [
            f"open {note3}",
            "reader-idle",
            "menu 51",
            "writing-select 6 6",
            f"drop-and-close {img3}",
            "reader-idle",
            "host-count 1",
            "source-bytes Hello␊![](sample.png)␊",
        ],
        home=d3 / "home",
        guard=g3,
    )
    print("SAVE-143 passed: clean document with pending image insertion stays open and inserts image.", flush=True)

    # ------------------------------------------------------------------
    # 4. SAVE-184: Saving a recovered note starts watching its new file.
    # ------------------------------------------------------------------
    d4 = root / "recover_watch"
    d4.mkdir()
    g4 = d4 / "guard"
    g4.mkdir()
    h4 = d4 / "home"
    h4.mkdir()
    (h4 / "config").write_text("autosave = false\n")
    run_drive(
        d4,
        ["menu 3", "writing-select 0 0", "type Recovered note", "reader-idle"],
        home=h4,
        guard=g4,
    )
    assert list((g4 / ".drafts").glob("draft-*.smd"))
    saved4 = g4 / "WatchedAfterRecovery.md"
    marker4 = d4 / "saved4.png"
    done4 = g4 / ".writer-done"
    steps4 = d4 / "steps4"
    steps4.write_text("\n".join([
        "reader-idle",
        "source-bytes Recovered note",
        f"panel {saved4}",
        "menu 53",
        "reader-idle",
        "menu 50",  # toggle back to Read mode so watcher reloads cleanly
        "in-read",
        "reader-idle",
        f"shot {marker4}",
        "wait-for-writer",
        "reader-idle",
        "reader-idle",
        "at ExternalUpdateAfterRecovery",
        "menu 7",
        "quit?",
    ]))
    env4 = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h4), SIMPLEMD_BLOOD_EDIT_ONLY=str(g4), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps4], env=env4, stderr=subprocess.PIPE) as p:
        until(p, marker4)
        assert saved4.read_text() == "Recovered note"
        saved4.write_text("# ExternalUpdateAfterRecovery\n")
        done4.touch()
        assert p.wait(timeout=15) == 0, p.stderr.read().decode("utf-8", "replace")
    print("SAVE-184 passed: saving a recovered note starts watching its new file.", flush=True)

    # ------------------------------------------------------------------
    # 5. SAVE-176: Quit rejects new opens during settlement and admits
    #    later opens after cancellation.
    # ------------------------------------------------------------------
    d5 = root / "quit_opens"
    d5.mkdir()
    g5 = d5 / "guard"
    g5.mkdir()
    n5a = g5 / "Dirty5.md"
    n5a.write_text("Start")
    n5b = g5 / "BlockedDuringQuit.md"
    n5b.write_text("Blocked")
    n5c = g5 / "AllowedAfterCancel.md"
    n5c.write_text("Allowed")
    run_drive(
        d5,
        [
            f"open {n5a}",
            "reader-idle",
            "menu 51",
            "writing-select 0 0",
            "type Edit",
            f"quit-rejects-open {n5b}",
            "reader-idle",
            f"open {n5c}",
            "reader-idle",
            "at Allowed",
        ],
        home=d5 / "home",
        guard=g5,
    )
    print("SAVE-176 passed: quit rejects new opens during settlement and admits later opens after cancellation.", flush=True)

    # ------------------------------------------------------------------
    # 6. SAVE-98: Move retains undo/CLI waiter, resets Git compare, and
    #    reattaches watcher on the new path.
    # ------------------------------------------------------------------
    d6g = root / "move_git"
    d6g.mkdir()
    g6g = d6g / "repo"
    g6g.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=g6g, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=g6g, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=g6g, check=True)
    n6g = g6g / "Doc.md"
    n6g.write_text("Initial line\n")
    subprocess.run(["git", "add", "Doc.md"], cwd=g6g, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=g6g, check=True)
    n6g.write_text("Changed line\n")
    moved6g = g6g / "DocMoved.md"
    h6g = d6g / "home"
    h6g.mkdir()
    (h6g / "config").write_text("autosave = false\n")
    m6g = d6g / "m6g.png"
    done6g = g6g / ".writer-done"
    steps6g = d6g / "steps6g"
    steps6g.write_text("\n".join([
        f"open {n6g}",
        "reader-idle",
        "menu 317",  # Compare with Last Commit
        "reader-idle",
        "git-state true 1 1 1 []",
        f"panel {moved6g}",
        "menu 75",   # Move -> resets git compare & reattaches watcher
        "reader-idle",
        "git-state false 0 0 0 []",
        f"shot {m6g}",
        "wait-for-writer",
        "reader-idle",
        "reader-idle",
        "at RewatchedAfterMove",
        "menu 7",
        "quit?",
    ]))
    env6g = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h6g), SIMPLEMD_BLOOD_EDIT_ONLY=str(g6g), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps6g], env=env6g, stderr=subprocess.PIPE) as p:
        until(p, m6g)
        assert moved6g.exists() and not n6g.exists()
        moved6g.write_text("# RewatchedAfterMove\n")
        done6g.touch()
        assert p.wait(timeout=15) == 0, p.stderr.read().decode("utf-8", "replace")
    print("SAVE-98 passed: Move resets Git compare status and reattaches watcher on new path.", flush=True)

    # ------------------------------------------------------------------
    # 7. CLIP-52: Deletion copy shows success notice and puts removed text
    #    on clipboard.
    # ------------------------------------------------------------------
    d6 = root / "clip_removal"
    d6.mkdir()
    g6 = d6 / "guard"
    g6.mkdir()
    h6 = d6 / "home"
    h6.mkdir()
    (h6 / "config").write_text("autosave = false\n")
    n6 = g6 / "Removed.md"
    n6.write_text("Keep this.\n\nRemoved paragraph.\n\nKeep end.\n")
    m6 = d6 / "m6.png"
    done6 = g6 / ".writer-done"
    steps6 = d6 / "steps6"
    steps6.write_text("\n".join([
        f"open {n6}",
        "reader-idle",
        f"shot {m6}",
        "wait-for-writer",
        "reader-idle",
        "reader-idle",
        "open-removal 0",
        "removal-copy",
        "notice-is Copied removed text.",
        "clipboard-is Removed paragraph.",
        "deny-copy",
        "removal-copy",
        "notice-is Could not write to the clipboard.",
        "menu 7",
        "quit?",
    ]))
    env6 = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(h6), SIMPLEMD_BLOOD_EDIT_ONLY=str(g6), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", steps6], env=env6, stderr=subprocess.PIPE) as p:
        until(p, m6)
        n6.write_text("Keep this.\n\nKeep end.\n")
        done6.touch()
        assert p.wait(timeout=15) == 0, p.stderr.read().decode("utf-8", "replace")
    print("CLIP-52 passed: deletion copy shows success/failure notices and copies removed text.", flush=True)
