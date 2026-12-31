"""Headless saving checks: read-only folder, hard links, read-mode task autosave, recovery cleanup and failure notices."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()


def run(root, steps, autosave=False, kill_on=None):
    home = root / "home"
    home.mkdir(exist_ok=True)
    (home / "config").write_text(f"autosave = {'true' if autosave else 'false'}\n")
    script = root / "steps"
    script.write_text(steps.replace("@", str(root)))
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE, text=True) as child:
        out = []
        try:
            if kill_on:
                for line in child.stderr:
                    out.append(line)
                    if kill_on in line:
                        child.kill()
                        break
            out.append(child.communicate(timeout=20)[1])
            return child.returncode, "".join(out)
        finally:
            if child.poll() is None:
                child.kill()


def readonly_folder_and_hard_link(root):
    ro_file = root / "readonly.md"
    ro_file.write_text("locked-bytes")
    ro_file.chmod(0o444)
    try:
        rc, log = run(root, f"open {ro_file}\nsay\nmenu 51\nsay\nmenu 7\nquit?\n")
        assert rc == 0 and "read-only" in log, (rc, log)
        assert ro_file.read_text() == "locked-bytes"
    finally:
        ro_file.chmod(0o600)

    ro_dir = root / "locked-dir"
    ro_dir.mkdir()
    note = ro_dir / "note.md"
    note.write_text("before")
    ro_dir.chmod(0o500)
    try:
        rc, log = run(root, f"open {note}\nsay\nmenu 51\nsay\nmenu 7\nquit?\n")
        assert rc == 0 and "read-only" in log, (rc, log)
        assert note.read_text() == "before"
        assert [p.name for p in ro_dir.iterdir()] == ["note.md"]
    finally:
        ro_dir.chmod(0o700)

    linked = root / "linked.md"
    alias = root / "alias.md"
    linked.write_text("shared")
    os.link(linked, alias)
    ino = linked.stat().st_ino
    rc, log = run(root, f"open {linked}\nsay\nmenu 51\nsay\nmenu 7\nquit?\n")
    assert rc == 0 and "read-only" in log, (rc, log)
    assert linked.stat().st_ino == alias.stat().st_ino == ino
    assert linked.read_text() == "shared" and alias.read_text() == "shared"


def read_task_autosave(root):
    note = root / "tasks.md"
    note.write_text("- [ ] Review\n")
    # Toggle one task directly from Read mode and wait past the 900 ms idle autosave deadline.
    steps = (
        f"open {note}\n"
        "at Review\n"
        "drag Review\n"
        "menu 67\n"
        + "say\n" * 16
        + "menu 7\nquit?\n"
    )
    rc, log = run(root, steps, autosave=True)
    assert rc == 0, (rc, log)
    assert note.read_text() == "- [x] Review\n", (note.read_text(), log)

    # A failed Read-mode task toggle must not leave allow_autosave sticky for a later edit or no-op TASK.
    # Deny add_file on .drafts so Read-mode menu 67 sets allow_autosave=true and fails in begin_edit,
    # then restore .drafts, enter Source mode at a non-task line, run no-op TASK (menu 67), type 1 char.
    same = root / "same_pane.md"
    same.write_text("plain header\n\n- [ ] Review\n")
    logs = root / ".drafts"
    logs.mkdir(mode=0o700, exist_ok=True)
    steps_same = (
        f"open {same}\n"
        "at Review\n"
        "drag Review\n"
        "menu 67\n"
        "private-paste restore-logs\n"
        "say\n"
        "wait-for-writer\n"
        "menu 51\n"
        "source-drag 0 0\n"
        "menu 67\n"
        "type x\n"
        + "reader-idle\n" * 4
        + "say\n"
    )
    home = root / "home"
    home.mkdir(exist_ok=True)
    (home / "config").write_text("autosave = true\n")
    script = root / "steps_same"
    script.write_text(steps_same)
    done = root / ".writer-done"
    done.unlink(missing_ok=True)
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
    logs.chmod(0o500)
    try:
        with subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE, text=True) as child:
            out = []
            restored = False
            try:
                for line in child.stderr:
                    out.append(line)
                    if not restored and "copied [restore-logs]" in line:
                        restored = True
                        logs.chmod(0o700)
                        done.touch()
                out.append(child.communicate(timeout=20)[1])
                assert child.returncode == 0 and restored, (restored, "".join(out))
            finally:
                if child.poll() is None:
                    child.kill()
    finally:
        logs.chmod(0o700)
    assert same.read_text() == "plain header\n\n- [ ] Review\n", (same.read_text(), "".join(out))


def recovery_cleanup_and_notice(root):
    same = root / "same.md"
    diff = root / "diff.md"
    same.write_text("alpha\n")
    diff.write_text("bravo\n")
    # Kill with unsaved edits in both tabs.
    rc, _ = run(root, f"open {same}\nmenu 51\ntype X\nopen {diff}\nmenu 51\ntype Y\nsay\n", kill_on="windows ")
    drafts = list((root / ".drafts").glob("draft-*.smd"))
    assert len(drafts) == 2, drafts
    # Make same.md on disk match its draft so startup drops it and keeps only diff.md's draft.
    same.write_text("Xalpha\n")
    rc, log = run(root, "say\nsource-bytes Ybravo␊\n")
    assert rc == 0 and "FAILED" not in log, (rc, log)
    assert diff.read_text() == "bravo\n"
    # Only the differing draft remains (now restarted under a new draft file).
    remaining = list((root / ".drafts").glob("draft-*.smd"))
    assert len(remaining) == 1, remaining

    # Unwritable recovery folder reports an error instead of failing silently.
    logs = root / ".drafts"
    logs.chmod(0o500)
    try:
        rc, log = run(root, f"open {same}\nsay\nmenu 51\nsay\n")
        assert rc == 0 and ("read-only" in log or "Recovery failed" in log or "Could not open the recovery folder" in log), (rc, log)
    finally:
        logs.chmod(0o700)


def damaged_suppresses_save_as(root):
    bad = root / "bad.md"
    bad.write_bytes(b"a\xffb")
    ro = root / "ro.md"
    ro.write_text("ordinary read-only\n")
    ro.chmod(0o444)
    try:
        rc, log = run(root, f"open {bad}\nsay\nsave-as-menu false true false\nmenu 53\nsay\nmenu 51\nsay\n"
                            f"open {ro}\nsay\nsave-as-menu true false false\nmenu 44\nsave-as-menu false false true\nmenu 44\nmenu 7\nquit?\n")
        assert rc == 0 and "not UTF-8" in log and bad.read_bytes() == b"a\xffb", (rc, log)
    finally:
        ro.chmod(0o600)


def readonly_move_and_folder_suggestion(root):
    # Open a 0444 read-only UTF-8 note with a relative image link in Read mode and Move it to a new folder.
    # It must move without making the note writable, preserve mode 0444 and inode, warn about relative links,
    # and update Office.last_folder so a subsequent untitled Save As suggests the new folder.
    src_dir = root / "src"
    dst_dir = root / "dst"
    src_dir.mkdir()
    dst_dir.mkdir()
    ro = src_dir / "readonly.md"
    exact = "Read-only note with ![diagram](img/arch.png)\n"
    ro.write_text(exact)
    ro.chmod(0o444)
    orig_ino = ro.stat().st_ino
    moved = dst_dir / "moved.md"
    untitled_target = dst_dir / "first.md"
    occupied = dst_dir / "occupied.md"
    occupied.write_text("keep-occupied")
    try:
        steps = (
            f"open {ro}\n"
            "say\n"
            f"panel {moved}\n"
            "menu 75\n"
            "say\n"
            # Moving into an occupied target must be refused without touching occupied.md.
            f"panel {occupied}\n"
            "menu 75\n"
            "say\n"
            # New untitled note -> Save As must suggest dst_dir (Office.last_folder from the move).
            "menu 3\n"
            "menu 51\n"
            "type hello\n"
            f"panel {untitled_target}\n"
            "menu 53\n"
            f"panel-folder {dst_dir}\n"
            "say\n"
            "menu 7\n"
            "quit?\n"
        )
        rc, log = run(root, steps)
        assert rc == 0 and "FAILED" not in log, (rc, log)
        assert not ro.exists(), "source should be gone after Move"
        assert moved.exists(), "moved file should exist"
        assert moved.read_text() == exact
        assert moved.stat().st_ino == orig_ino, "Move must preserve inode"
        assert (moved.stat().st_mode & 0o777) == 0o444, f"mode changed: {oct(moved.stat().st_mode)}"
        assert "Check relative links and images in the new folder." in log, log
        assert occupied.read_text() == "keep-occupied"
        assert untitled_target.read_text() == "hello"
    finally:
        if ro.exists():
            ro.chmod(0o600)
        if moved.exists():
            moved.chmod(0o600)


def read_message_closes(root):
    # A refused Duplicate is told. The saved note then closes after that one message, and nothing is written.
    note, taken = root / "note.md", root / "taken.md"
    note.write_text("words\n")
    taken.write_text("other\n")
    rc, log = run(root, f"open {note}\npanel {taken}\nmenu 74\nnotice-idle\nsay-status\nclose-choice retry\nmenu 7\n"
        "close-asked Could not save \u201cnote.md\u201d: That name is taken. Choose another name.\nquit?\n")
    assert rc == 0 and "FAILED" not in log, (rc, log)
    assert (note.read_text(), taken.read_text()) == ("words\n", "other\n")


for fn in (read_message_closes, readonly_folder_and_hard_link, read_task_autosave, recovery_cleanup_and_notice, damaged_suppresses_save_as, readonly_move_and_folder_suggestion):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        print(fn.__name__, flush=True)
        fn(Path(tmp).resolve())
print("save_parity passed")
