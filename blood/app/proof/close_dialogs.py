"""Verify real OS close dialogs with unsaved text on Linux and Windows.

Checks all three close dialog choices on a real visible window:
1. Cancel keeps the unsaved text, draft, and window open.
2. Save writes the unsaved text to disk, clears the draft, and closes cleanly.
3. Don't Save discards only what the person saw:
   - closing one unsaved tab leaves a second unsaved tab and its draft intact;
   - external disk edits written while the dialog is open survive Don't Save;
   - the discarded tab's draft is removed so reopening does not resurrect it.
"""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("GITHUB_ACTIONS") == "true" or os.environ.get("SIMPLEMD_XVFB") == "1"
win = sys.platform == "win32"
port = "windows" if win else "linux"
sys.path.insert(0, str(Path(port).resolve()))
import window_input as ui

exe = Path(sys.argv[1]).resolve()
assert exe.is_file(), exe


def wait(proc, fn, why, limit=10.0):
    end = time.monotonic() + limit
    while time.monotonic() < end:
        assert proc.poll() is None, (why, "unexpected exit", proc.returncode)
        val = fn()
        if val:
            return val
        time.sleep(0.05)
    raise AssertionError(f"Timeout waiting for {why}")


def key(proc, window, *keys):
    wait(proc, lambda: ui.active(window), f"focus before {keys}")
    ui.key(*keys)
    time.sleep(0.22)


def copy_editor(proc, window):
    ui.clipboard("pending")
    key(proc, window, "ctrl", "a")
    key(proc, window, "ctrl", "c")
    text = wait(proc, lambda: (v if (v := ui.clipboard()) != "pending" else None), "clipboard copy")
    key(proc, window, "ctrl", "Home")
    return text


def choose_save():
    ui.key("Return")
    time.sleep(0.25)


def choose_dont_save():
    if win:
        ui.key("n")
    else:
        ui.key("alt", "d")
    time.sleep(0.25)


def launch(root: Path, *files: Path):
    profile = root / "profile"
    profile.mkdir(exist_ok=True)
    (profile / "config").write_text("appearance = light\ntab-style = top\nautosave = false\nui-motion = off\n", encoding="utf-8")
    env = dict(
        os.environ,
        HOME=str(root),
        SIMPLEMD_BLOOD_HOME=str(profile),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
        SIMPLEMD_BLOOD_SCALE="1",
        GSETTINGS_BACKEND="memory",
        LANG="C.UTF-8",
    )
    env.pop("DBUS_SESSION_BUS_ADDRESS", None)
    log = root / "close-dialogs.log"
    out = log.open("w", encoding="utf-8")
    proc = subprocess.Popen([str(exe), *map(str, files)], env=env, cwd=root, stdout=out, stderr=out)
    return proc, log, out


def test_cancel_and_save():
    print("=== Close dialog: Cancel then Save ===", flush=True)
    with tempfile.TemporaryDirectory(prefix="smd-close-save-") as td:
        root = Path(td).resolve()
        note = root / "Note.md"
        orig = "# Original\n\nBody text.\n"
        note.write_bytes(orig.encode())
        drafts = root / ".drafts"
        proc, log, out = launch(root, note)
        try:
            window = wait(proc, lambda: ui.find(proc.pid), "main window", 15.0)
            ui.focus(window)
            wait(proc, lambda: ui.active(window) and "original" in ui.title(window).lower(), "note title")
            ui.resize(window, 800, 560)
            time.sleep(0.3)

            # Switch to Source mode and make an unsaved edit.
            key(proc, window, "ctrl", "alt", "3")
            key(proc, window, "ctrl", "Home")
            ui.type_text("unsaved ")
            time.sleep(0.3)
            wait(proc, lambda: drafts.exists() and len(list(drafts.glob("draft-*.smd"))) == 1, "draft written")
            assert copy_editor(proc, window) == "unsaved " + orig

            # 1. Trigger close -> Cancel (Escape) keeps text, draft, and window.
            ui.key("ctrl", "q")
            wait(proc, lambda: ui.dialog(window) is not None, "close dialog (Cancel)")
            time.sleep(0.25)
            ui.key("Escape")
            wait(proc, lambda: ui.dialog(window) is None and ui.active(window), "dialog closed after Cancel")
            assert proc.poll() is None, "window closed on Cancel"
            assert copy_editor(proc, window) == "unsaved " + orig
            assert note.read_bytes() == orig.encode(), "Cancel modified disk file"
            assert len(list(drafts.glob("draft-*.smd"))) == 1, "Cancel dropped draft"
            print("  PASS Cancel kept text, draft, and window", flush=True)

            # 2. Trigger close -> Save (Return) saves to disk, clears draft, and exits cleanly.
            ui.key("ctrl", "q")
            wait(proc, lambda: ui.dialog(window) is not None, "close dialog (Save)")
            time.sleep(0.25)
            choose_save()
            rc = proc.wait(timeout=12)
            assert rc == 0, (rc, log.read_text(errors="replace")[-600:])
            assert note.read_bytes() == ("unsaved " + orig).encode(), note.read_bytes()
            assert not list(drafts.glob("draft-*.smd")), list(drafts.glob("draft-*.smd"))
            print("  PASS Save persisted text, cleared draft, and closed cleanly", flush=True)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
            out.close()


def test_dont_save_discards_only_what_was_seen():
    print("=== Close dialog: Don't Save discards only what was seen ===", flush=True)
    with tempfile.TemporaryDirectory(prefix="smd-close-discard-") as td:
        root = Path(td).resolve()
        first = root / "First.md"
        second = root / "Second.md"
        first_orig = "# First\n\nAlpha.\n"
        second_orig = "# Second\n\nBeta.\n"
        first.write_bytes(first_orig.encode())
        second.write_bytes(second_orig.encode())
        drafts = root / ".drafts"

        proc, log, out = launch(root, first, second)
        try:
            window = wait(proc, lambda: ui.find(proc.pid), "main window", 15.0)
            ui.focus(window)
            wait(proc, lambda: ui.active(window) and ("first" in ui.title(window).lower() or "second" in ui.title(window).lower()), "initial tab")
            ui.resize(window, 840, 580)
            time.sleep(0.35)

            # Make sure we edit Second.md first, then First.md.
            if "first" in ui.title(window).lower():
                key(proc, window, "ctrl", "Tab")
                wait(proc, lambda: "second" in ui.title(window).lower(), "switch to Second")
            key(proc, window, "ctrl", "alt", "3")
            key(proc, window, "ctrl", "Home")
            ui.type_text("keep2 ")
            time.sleep(0.3)
            assert copy_editor(proc, window) == "keep2 " + second_orig

            # Switch to First.md and make an unsaved edit there too.
            key(proc, window, "ctrl", "Tab")
            wait(proc, lambda: "first" in ui.title(window).lower(), "switch to First")
            key(proc, window, "ctrl", "alt", "3")
            key(proc, window, "ctrl", "Home")
            ui.type_text("drop1 ")
            time.sleep(0.3)
            assert copy_editor(proc, window) == "drop1 " + first_orig
            wait(proc, lambda: drafts.exists() and len(list(drafts.glob("draft-*.smd"))) == 2, "two drafts written")

            # Close ONLY First.md with Ctrl+W and choose Don't Save.
            ui.key("ctrl", "w")
            wait(proc, lambda: ui.dialog(window) is not None, "close dialog for First.md")
            time.sleep(0.25)
            choose_dont_save()
            wait(proc, lambda: ui.dialog(window) is None and ui.active(window) and "second" in ui.title(window).lower(), "First closed, Second active")

            # First.md untouched on disk, its draft removed; Second.md's unsaved text & draft preserved!
            assert first.read_bytes() == first_orig.encode(), "Don't Save modified First.md"
            wait(proc, lambda: len(list(drafts.glob("draft-*.smd"))) == 1, "only Second's draft remains")
            assert copy_editor(proc, window) == "keep2 " + second_orig
            print("  PASS Don't Save on First.md kept Second.md's unsaved text and draft", flush=True)

            # Now close Second.md with Ctrl+Q -> while dialog is open, an external writer updates Second.md.
            ui.key("ctrl", "q")
            wait(proc, lambda: ui.dialog(window) is not None, "close dialog for Second.md")
            time.sleep(0.25)
            ext = b"# External\n\nWritten while dialog was open.\n"
            tmp_ext = root / "Second.tmp"
            tmp_ext.write_bytes(ext)
            os.replace(tmp_ext, second)
            choose_dont_save()
            rc = proc.wait(timeout=12)
            assert rc == 0, (rc, log.read_text(errors="replace")[-600:])
            assert second.read_bytes() == ext, "Don't Save clobbered external write made while dialog was open"
            assert not list(drafts.glob("draft-*.smd")), list(drafts.glob("draft-*.smd"))
            print("  PASS Don't Save preserved external disk edit and cleared only seen draft", flush=True)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
            out.close()


if __name__ == "__main__":
    test_cancel_and_save()
    test_dont_save_discards_only_what_was_seen()
    print("ALL REAL CLOSE DIALOG PROOFS PASSED", flush=True)
