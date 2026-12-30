"""Headless watch and review-lock checks: lock failure messages, clean hidden quit, change navigation wrap."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import quote

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()


def write_lf(path: Path, text: str):
    path.write_bytes(text.encode("utf-8"))


def run(root, steps, on_line=None, autosave=False):
    home = root / "home"
    home.mkdir(exist_ok=True)
    write_lf((home / "config"), f"autosave = {'true' if autosave else 'false'}\n")
    script = root / "steps"
    write_lf(script, steps.replace("@", str(root)))
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
    with subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE, text=True) as child:
        out = []
        fired = False
        try:
            if on_line:
                trigger, action = on_line
                for line in child.stderr:
                    out.append(line)
                    if not fired and trigger in line:
                        fired = True
                        action()
                        (root / ".writer-done").touch()
            out.append(child.communicate(timeout=20)[1])
            return child.returncode, "".join(out)
        finally:
            if child.poll() is None:
                child.kill()


def lock_messages(root):
    note = root / "note.md"
    write_lf(note, "alpha\n")
    # 1. Untitled tab refuses lock.
    rc, log = run(root, "menu 3\nmenu 44\nsay\nmenu 7\nquit?\n")
    assert rc == 0 and "Open a saved file in Read first." in log, (rc, log)
    # 2. Dirty tab refuses lock with distinct message; after save it locks and blocks edits.
    rc, log = run(root, f"open {note}\nmenu 51\ntype X\nmenu 50\nmenu 44\nsay\nmenu 52\nsay\nmenu 44\nsay\nmenu 51\nsay\nmenu 44\nmenu 7\nquit?\n")
    assert rc == 0, (rc, log)
    assert "Save your changes before locking this tab." in log, log
    assert "Unlock review to edit this file." in log, log
    assert note.read_text() == "Xalpha\n"
    # 3. Missing file refuses lock with distinct message.
    rc, log = run(
        root,
        f"open {note}\nsay\nwait-for-writer\nsay\nsay\nsay\nmenu 44\nsay\n",
        on_line=("windows ", lambda: note.unlink()),
    )
    assert rc == 0 and "Save the missing file before locking it." in log, (rc, log)


def clean_hidden_tab_closes_after_external_rewrite(root):
    hidden = root / "hidden.md"
    active = root / "active.md"
    write_lf(hidden, "first\n")
    write_lf(active, "front\n")
    rc, log = run(
        root,
        f"open {hidden}\nopen {active}\nsay\nwait-for-writer\nsay\nsay\nsay\nmenu 7\nquit?\n",
        on_line=("file active.md", lambda: write_lf(hidden, "rewritten externally\n")),
    )
    assert rc == 0, (rc, log)
    assert hidden.read_text() == "rewritten externally\n"
    assert not list((root / ".drafts").glob("draft-*.smd"))


def change_navigation_wraps_and_clears(root):
    note = root / "changes.md"
    write_lf(note, "a\n\nb\n\nc\n\nd\n")

    def rewrite():
        tmp = root / "tmp"
        write_lf(tmp, "A\n\nb\n\nc\n\nD\n")
        tmp.replace(note)

    rc, log = run(
        root,
        f"open {note}\nsay\nwait-for-writer\nsay\nsay\nsay\nmenu 90\nsay\nmenu 90\nsay\nmenu 90\nsay\nmenu 91\nsay\nmenu 42\nsay\nmenu 7\nquit?\n",
        on_line=("windows ", rewrite),
    )
    assert rc == 0, (rc, log)
    assert "Change 1 of 2" in log and "Change 2 of 2" in log, log
    assert log.count("Change 1 of 2") >= 2 and log.count("Change 2 of 2") >= 2, log
    assert "changed false" in log or "changed true" not in log.splitlines()[-2], log


def locked_scheme_line_jump_and_atomic_replace(root):
    # 1. Scheme line jump on a locked tab retains Read mode and jumps to the target line (LOCK-07).
    long_note = root / "long.md"
    write_lf(long_note, "# Coast\n\n" + "Water\n\n" * 100 + "# Arrival\n\nPort\n")
    url = "simplemd-blood://open?path=" + quote(str(long_note), safe="") + "&line=203"
    rc, log = run(
        root,
        f"open {long_note}\nmenu 44\nopen-scheme 10 {url}\nin-read\nreview 1\nat Arrival\nmenu 44\nmenu 7\nquit?\n",
    )
    assert rc == 0, (rc, log)
    assert "Unlock review to edit this file." not in log, log

    # 2. Locked tab accepts an external atomic replacement without enabling source edits (LOCK-06, LOCK-11, LOCK-14).
    watched = root / "watched.md"
    write_lf(watched, "first\n")

    def atomic_replace():
        tmp = root / "swap.tmp"
        write_lf(tmp, "second\n")
        tmp.replace(watched)

    rc, log = run(
        root,
        f"open {watched}\nmenu 44\nsay\nwait-for-writer\nreader-idle\nsay\nsay\nin-read\nreview 1\nmenu 51\nsay\nin-read\nreview 1\nmenu 44\nmenu 7\nquit?\n",
        on_line=("windows ", atomic_replace),
    )
    assert rc == 0, (rc, log)
    assert "bytes 7" in log and "changed true" in log, log
    assert "Unlock review to edit this file." in log, log


for fn in (
    lock_messages,
    clean_hidden_tab_closes_after_external_rewrite,
    change_navigation_wraps_and_clears,
    locked_scheme_line_jump_and_atomic_replace,
):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        print(fn.__name__, flush=True)
        fn(Path(tmp).resolve())
print("watch_lock_parity passed")
