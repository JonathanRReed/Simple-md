"""Headless proofs for LOCK-03 and real-app WATCH settling, case/Unicode, post-save inode, symlink target folder, and focus-clear."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()


def run(root, steps, actions=None, autosave=False):
    """actions: list of (trigger_substring, fn) executed in order; each touches .writer-done."""
    home = root / "home"
    home.mkdir(exist_ok=True)
    (home / "config").write_text(f"autosave = {'true' if autosave else 'false'}\n", encoding="utf-8", newline="\n")
    script = root / "steps"
    script.write_text(steps.replace("@", str(root)), encoding="utf-8", newline="\n")
    env = dict(
        os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
        SIMPLEMD_BLOOD_DRAW="cpu",
    )
    queue = list(actions or [])
    idx = 0
    done = root / ".writer-done"
    done.unlink(missing_ok=True)
    with subprocess.Popen([exe, "--headless-drive", script], env=env, stderr=subprocess.PIPE, text=True, encoding="utf-8") as child:
        out = []
        try:
            if queue:
                for line in child.stderr:
                    out.append(line)
                    if idx < len(queue) and queue[idx][0] in line:
                        fn = queue[idx][1]
                        touch = queue[idx][2] if len(queue[idx]) > 2 else True
                        idx += 1
                        fn()
                        if touch:
                            done.touch()
            out.append(child.communicate(timeout=25)[1])
            assert idx == len(queue), (idx, len(queue), "".join(out))
            return child.returncode, "".join(out)
        finally:
            if child.poll() is None:
                child.kill()


def locked_recreate_and_save_as(root):
    # LOCK-03: locked note refuses forced save, allows explicit Recreate after deletion,
    # and allows Save As to another path when missing/deleted without touching original.
    note = root / "locked.md"
    note.write_text("protected body\n")
    copy_path = root / "locked-copy.md"
    steps = (
        f"open {note}\n"
        "menu 44\n"
        "private-paste step1\n"
        "say\n"
        "wait-for-writer\n"
        + "say\n" * 6
        # Forced Save over a locked file is blocked.
        + "menu 52\n"
        "say\n"
        # Save As to another path while missing succeeds.
        f"panel {copy_path}\n"
        "menu 53\n"
        + "say\n" * 4
        # Explicit Recreate restores the missing locked file at its own path.
        + "menu 119\n"
        + "say\n" * 4
        + "menu 44\n"
        "menu 7\n"
        "quit?\n"
    )
    rc, log = run(root, steps, actions=[("copied [step1]", lambda: note.unlink())])
    assert rc == 0 and "FAILED" not in log, (rc, log)
    assert "Unlock review to edit this file." in log, log
    assert copy_path.read_text() == "protected body\n"
    assert note.read_text() == "protected body\n"


def case_and_unicode_watch(root):
    # WATCH-63: real app sm_watch detects writes via case variant (macOS/Windows) and Unicode names (all systems).
    note = root / "case_note.md"
    note.write_text("before\n", encoding="utf-8", newline="\n")
    upper = root / ("CASE_NOTE.MD" if sys.platform != "linux" else "case_note.md")
    rc, log = run(
        root,
        f"open {note}\nprivate-paste go\nsay\nwait-for-writer\n" + "say\n" * 6 + "source-bytes after-case␊\nmenu 7\nquit?\n",
        actions=[("copied [go]", lambda: upper.write_text("after-case\n", encoding="utf-8", newline="\n"))],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)

    nfc = root / "caf\u00e9.md"
    nfd = root / ("cafe\u0301.md" if sys.platform == "darwin" else "caf\u00e9.md")
    nfc.write_text("before\n", encoding="utf-8", newline="\n")
    rc, log = run(
        root,
        f"open {nfc}\nprivate-paste go\nsay\nwait-for-writer\n" + "say\n" * 6 + "source-bytes after-nfd␊\nmenu 7\nquit?\n",
        actions=[("copied [go]", lambda: nfd.write_text("after-nfd\n", encoding="utf-8", newline="\n"))],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)


def settle_empty_partial_and_rapid(root):
    # WATCH-66, 67, 68, 69, 71, 77, 78:
    # 1. Hidden tab during a 50 ms truncate-and-write pause never opens the prefix.
    hidden = root / "hidden.md"
    front = root / "front.md"
    hidden.write_text("initial\n")
    front.write_text("front\n")

    def paused_prefix_write():
        with open(hidden, "wb") as f:
            f.write(b"prefix")
            f.flush()
            time.sleep(0.05)
            f.write(b"-complete\n")
            f.flush()

    rc, log = run(
        root,
        f"open {hidden}\nopen {front}\nprivate-paste go\nsay\nwait-for-writer\n"
        + "say\n" * 6
        + f"open {hidden}\nsource-bytes prefix-complete␊\nmenu 7\nquit?\n",
        actions=[("copied [go]", paused_prefix_write)],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)

    # 2. Visible tab: truncate to empty -> 30 ms -> partial UTF-8 -> 30 ms -> valid final text.
    vis = root / "visible.md"
    vis.write_text("start\n")

    def empty_then_partial_then_valid():
        vis.write_bytes(b"")
        time.sleep(0.03)
        vis.write_bytes(b"mid \xe2\x80")
        time.sleep(0.03)
        vis.write_bytes(b"settled-ok\n")

    rc, log = run(
        root,
        f"open {vis}\nprivate-paste go\nsay\nwait-for-writer\n" + "say\n" * 8 + "source-bytes settled-ok␊\nmenu 7\nquit?\n",
        actions=[("copied [go]", empty_then_partial_then_valid)],
    )
    assert rc == 0 and "FAILED" not in log and "not UTF-8" not in log, (rc, log)

    # 3. Truly emptied file settles after 80 ms to 0 bytes (WATCH-66).
    emp = root / "empty.md"
    emp.write_text("nonempty\n")
    rc, log = run(
        root,
        f"open {emp}\nprivate-paste go\nsay\nwait-for-writer\n" + "say\n" * 10 + "source-bytes \nmenu 7\nquit?\n",
        actions=[("copied [go]", lambda: emp.write_bytes(b""))],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)

    # 4. Rapid rewrites end on exact final text (WATCH-71, 67, 77).
    rapid = root / "rapid.md"
    rapid.write_text("rev-0\n", encoding="utf-8", newline="\n")

    def burst():
        for i in range(1, 20):
            rapid.write_text(f"rev-{i}\n", encoding="utf-8", newline="\n")
            time.sleep(0.004)

    rc, log = run(
        root,
        f"open {rapid}\nprivate-paste go\nsay\nwait-for-writer\n" + "say\n" * 8 + "source-bytes rev-19␊\nmenu 7\nquit?\n",
        actions=[("copied [go]", burst)],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)


def invalid_utf8_preserves_local_edits(root):
    # WATCH-70: invalid UTF-8 external write never replaces local edits automatically.
    note = root / "dirty.md"
    note.write_text("base\n")
    rc, log = run(
        root,
        f"open {note}\nmenu 51\ntype local-\nprivate-paste go\nsay\nwait-for-writer\n"
        + "say\n" * 8
        + "source-bytes local-base␊\n",
        actions=[("copied [go]", lambda: note.write_bytes(b"\xff\xfe\x80"))],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)
    assert note.read_bytes() == b"\xff\xfe\x80"


def recreated_hidden_and_reverted(root):
    # WATCH-79: recreated hidden file settles before acceptance.
    hidden = root / "reborn.md"
    front = root / "front.md"
    hidden.write_text("first\n")
    front.write_text("front\n")

    def recreate_paused():
        with open(hidden, "wb") as f:
            f.write(b"part")
            f.flush()
            time.sleep(0.04)
            f.write(b"-final\n")
            f.flush()

    rc, log = run(
        root,
        f"open {hidden}\nopen {front}\nprivate-paste del\nsay\nwait-for-writer\n"
        + "say\n" * 6
        + "private-paste mk\nsay\nwait-for-writer\n"
        + "say\n" * 8
        + f"open {hidden}\nsource-bytes part-final␊\nmenu 7\nquit?\n",
        actions=[
            ("copied [del]", lambda: hidden.unlink()),
            ("copied [mk]", recreate_paused),
        ],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)

    # WATCH-80: change reverted before acceptance settles cleanly back to original.
    rev = root / "reverted.md"
    rev.write_text("steady\n", encoding="utf-8", newline="\n")

    def write_then_revert():
        rev.write_text("transient\n", encoding="utf-8", newline="\n")
        time.sleep(0.015)
        rev.write_text("steady\n", encoding="utf-8", newline="\n")

    rc, log = run(
        root,
        f"open {rev}\nprivate-paste go\nsay\nwait-for-writer\n"
        + "say\n" * 8
        + "source-bytes steady␊\nmenu 7\nquit?\n",
        actions=[("copied [go]", write_then_revert)],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)
    assert "changed true" not in log, log


def post_save_new_inode_and_retargeted_symlink(root):
    # WATCH-83: immediately after saving (new inode), an in-place append (no directory change)
    # is detected by sm_watch on the new inode.
    note = root / "saved.md"
    note.write_text("base\n", encoding="utf-8", newline="\n")

    def inplace_append():
        with open(note, "a", encoding="utf-8", newline="\n") as f:
            f.write("ext\n")
            f.flush()

    rc, log = run(
        root,
        f"open {note}\nmenu 51\ntype own-\nmenu 52\n"
        + "say\n" * 6
        + "menu 50\nprivate-paste go\nsay\nwait-for-writer\n"
        + "say\n" * 8
        + "source-bytes own-base␊ext␊\nmenu 7\nquit?\n",
        actions=[("copied [go]", inplace_append)],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)

    # WATCH-85: retargeted symlink watches the new target's folder for atomic replacements.
    dir_a = root / "dir_a"
    dir_b = root / "dir_b"
    dir_a.mkdir()
    dir_b.mkdir()
    a_file = dir_a / "a.md"
    b_file = dir_b / "b.md"
    a_file.write_text("from-a\n", encoding="utf-8", newline="\n")
    b_file.write_text("from-b\n", encoding="utf-8", newline="\n")
    link = root / "sym.md"
    os.symlink(a_file, link)

    def retarget():
        tmp = root / "sym.tmp"
        os.symlink(b_file, tmp)
        tmp.replace(link)

    def atomic_replace_b():
        tmp = dir_b / "b.tmp"
        tmp.write_text("from-b-v2\n", encoding="utf-8", newline="\n")
        tmp.replace(b_file)

    rc, log = run(
        root,
        f"open {link}\nprivate-paste retarget\nsay\nwait-for-writer\n"
        + "say\n" * 8
        + "source-bytes from-b␊\n"
        "private-paste replace-b\nsay\nwait-for-writer\n"
        + "say\n" * 8
        + "source-bytes from-b-v2␊\nmenu 7\nquit?\n",
        actions=[
            ("copied [retarget]", retarget),
            ("copied [replace-b]", atomic_replace_b),
        ],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)


def focus_one_second_and_unread_while_away(root):
    # WATCH-04 & WATCH-05:
    # - Leaving after < 1 s visible keeps highlights on return.
    # - Leaving after >= 1 continuous second visible clears highlights on return.
    # - Updates arriving while away stay unread on return.
    t1 = root / "tab1.md"
    t2 = root / "tab2.md"
    t1.write_text("v0\n")
    t2.write_text("other\n")
    done = root / ".writer-done"

    rc, log = run(
        root,
        f"open {t1}\nopen {t2}\nopen {t1}\n"
        "private-paste edit1\nsay\nwait-for-writer\n"
        + "say\n" * 4
        # Briefly switch away (< 1 s) and return: must STILL show changed true!
        + f"open {t2}\nopen {t1}\n"
        "private-paste check-kept\nsay\n"
        # Wait > 1.0 s continuously visible on tab1 via notice-idle (2.2 s), then switch away and return.
        "notice-idle\n"
        + f"open {t2}\nopen {t1}\n"
        "private-paste check-cleared\nsay\n"
        # Switch to tab2, update tab1 while away, wait for watch reload, return to tab1: must show changed true!
        + f"open {t2}\n"
        "private-paste edit-away\nsay\n"
        + "say\n" * 8
        + f"open {t1}\n"
        "private-paste check-unread\nsay\n"
        "menu 7\nquit?\n",
        actions=[
            ("copied [edit1]", lambda: t1.write_text("v1\n"), True),
            ("copied [edit-away]", lambda: t1.write_text("v2\n"), False),
        ],
    )
    assert rc == 0 and "FAILED" not in log, (rc, log)
    lines = log.splitlines()

    def has_changed(marker):
        for i, line in enumerate(lines):
            if marker in line:
                return i > 0 and lines[i - 1].startswith("review ") and "changed true" in lines[i - 1]
        raise AssertionError(f"missing {marker} in:\n{log}")

    assert has_changed("copied [check-kept]"), log
    assert not has_changed("copied [check-cleared]"), log
    assert has_changed("copied [check-unread]"), log


for fn in (
    locked_recreate_and_save_as,
    case_and_unicode_watch,
    settle_empty_partial_and_rapid,
    invalid_utf8_preserves_local_edits,
    recreated_hidden_and_reverted,
    post_save_new_inode_and_retargeted_symlink,
    focus_one_second_and_unread_while_away,
):
    with tempfile.TemporaryDirectory(dir=exe.parent) as tmp:
        print(fn.__name__, flush=True)
        fn(Path(tmp).resolve())
print("watch_settle_parity passed")
