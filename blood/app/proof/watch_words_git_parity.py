"""Headless proofs for WATCH word-level UI (16-18, 90, 92-94), watcher edge cases (64, 65, 72, 75, 76, 99), and Git HEAD compare (19, 20, 23, 57, 89)."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()


def write_lf(path: Path, text: str):
    path.write_bytes(text.encode("utf-8"))


def run(root, steps, actions=None, autosave=False, output=False):
    """actions: list of (trigger_substring, fn[, touch_done]) executed in order."""
    home = root / "home"
    home.mkdir(exist_ok=True)
    write_lf((home / "config"), f"autosave = {'true' if autosave else 'false'}\n")
    script = root / "steps"
    write_lf(script, steps.replace("@", str(root)))
    env = dict(
        os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
        SIMPLEMD_BLOOD_DRAW="cpu",
    )
    if output:
        env.update(SIMPLEMD_BLOOD_OUTPUT_TEST="real", TMPDIR=str(root))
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
            try:
                out.append(child.communicate(timeout=30)[1])
            except subprocess.TimeoutExpired:
                child.kill()
                raise AssertionError("no end after 30 s: " + child.communicate()[1][-1500:]) from None
            assert idx == len(queue), (idx, len(queue), "".join(out))
            return child.returncode, "".join(out)
        finally:
            if child.poll() is None:
                child.kill()


def git(cwd, *args):
    env = dict(
        os.environ,
        GIT_AUTHOR_NAME="Test",
        GIT_AUTHOR_EMAIL="test@example.com",
        GIT_COMMITTER_NAME="Test",
        GIT_COMMITTER_EMAIL="test@example.com",
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL="NUL" if sys.platform == "win32" else "/dev/null",
        # Git tidies up in the background after a commit. Then it changes files, and the app gets the blame.
        GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="maintenance.auto", GIT_CONFIG_VALUE_0="false",
    )
    r = subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", check=True)
    return r.stdout


def atomic_write(path, content):
    tmp = path.parent / f".tmp-ext-{path.name}-{time.time_ns()}"
    write_lf(tmp, content)
    os.replace(tmp, path)


def removal_popup_copy_restore_escape_and_lock(root):
    # WATCH-16 (copy), WATCH-17 (restore when unlocked, refused when locked),
    # WATCH-18 (Escape dismiss), WATCH-94 (Show/Hide deleted inline without changing source).
    note = root / "words.md"
    before = "Alpha beta gamma delta epsilon.\n\nSecond paragraph unchanged.\n"
    after = "Alpha replaced gamma epsilon.\n\nSecond paragraph unchanged.\n"
    write_lf(note, before)
    steps = (
        f"open {note}\n"
        "private-paste ready\n"
        "say\n"
        "wait-for-writer\n"
        "reader-idle\n"
        # Toggle Show deleted on and off; source bytes must never change (WATCH-94).
        "removal-state false false false\n"
        "menu 316\n"
        "removal-state false false true\n"
        "menu 316\n"
        "removal-state false false false\n"
        # Open removal popup and dismiss with Escape (WATCH-18).
        "open-removal 0\n"
        "removal-state true true false\n"
        "key 27 0\n"
        "removal-state false false false\n"
        # Open removal popup and Copy removed text (WATCH-16).
        "open-removal 0\n"
        "removal-copy\n"
        "say\n"
        "key 27 0\n"
        # Lock for review -> Restore must not be offered (WATCH-17).
        "menu 44\n"
        "open-removal 0\n"
        "removal-state true false false\n"
        "key 27 0\n"
    # Unlock and restore removed text, undo & redo it, then save (WATCH-17).
        "menu 44\n"
        "open-removal 0\n"
        "removal-state true true false\n"
        "removal-restore\n"
        "reader-idle\n"
        "source-bytes Alpha␠beta␠gamma␠epsilon.␊␊Second␠paragraph␠unchanged.␊\n"
        # Undo must cleanly revert the restore back to the pre-restore bytes, and Redo restores again.
        "menu 51\n"
        "menu 54\n"
        "source-bytes Alpha␠replaced␠gamma␠epsilon.␊␊Second␠paragraph␠unchanged.␊\n"
        "menu 55\n"
        "source-bytes Alpha␠beta␠gamma␠epsilon.␊␊Second␠paragraph␠unchanged.␊\n"
        "menu 52\n"
        "reader-idle\n"
        "menu 7\n"
    )

    def rewrite():
        atomic_write(note, after)

    code, out = run(root, steps, actions=[("copied [ready]", rewrite)])
    assert code == 0, out
    assert "copied [beta]" in out, out
    final = note.read_text(encoding="utf-8")
    assert final == "Alpha beta gamma epsilon.\n\nSecond paragraph unchanged.\n", repr(final)

    # Restore must refuse without corrupting bytes when the file changed on disk after the popup opened.
    stale = root / "stale.md"
    write_lf(stale, "One old three.\n")
    stale_steps = (
        f"open {stale}\n"
        "private-paste step1\n"
        "say\n"
        "wait-for-writer\n"
        "reader-idle\n"
        "open-removal 0\n"
        "removal-state true true false\n"
        "private-paste clear\n"
        "say\n"
        "reader-idle\n"
        "private-paste step2\n"
        "say\n"
        "wait-for-writer\n"
        # An external write invalidates the open removal popup so Restore is refused and cannot corrupt the new text.
        "removal-state false false false\n"
        "source-bytes COMPLETELY-DIFFERENT-TEXT␊\n"
        "menu 7\n"
    )
    code2, out2 = run(
        root,
        stale_steps,
        actions=[
            ("copied [step1]", lambda: atomic_write(stale, "One new three.\n"), True),
            ("copied [clear]", lambda: (root / ".writer-done").unlink(missing_ok=True), False),
            ("copied [step2]", lambda: atomic_write(stale, "COMPLETELY-DIFFERENT-TEXT\n"), True),
        ],
    )
    assert code2 == 0, out2
    assert stale.read_text(encoding="utf-8") == "COMPLETELY-DIFFERENT-TEXT\n", stale.read_text(encoding="utf-8")

    # CRLF multi-line paragraph restore via Return key (key 13 0) must put back exact bytes without off-by-one drift.
    crlf = root / "crlf.md"
    for restore in ("removal-restore", "key 13 0"):
        crlf.write_bytes(b"Line one\r\nLine old here\r\nLine three\r\n")
        crlf_steps = (
            f"open {crlf}\n"
            "private-paste crlf1\n"
            "say\n"
            "wait-for-writer\n"
            "reader-idle\n"
            "open-removal 0\n"
            f"{restore}\n"
            "reader-idle\n"
            "menu 52\n"
            "reader-idle\n"
            "menu 7\n"
        )
        code3, out3 = run(
            root,
            crlf_steps,
            actions=[("copied [crlf1]", lambda: crlf.write_bytes(b"Line one\r\nLine new here\r\nLine three\r\n"))],
        )
        assert code3 == 0, out3
        assert crlf.read_bytes() == b"Line one\r\nLine old here\r\nLine three\r\n", repr(crlf.read_bytes())


def removal_pointer_and_keyboard(root):
    for mode in (94, 59, 84):  # Zen, Live Preview and Side by Side
        note = root / f"pier-{mode}.md"
        before = "At the old pier today.\n"
        after = "At the new pier today.\n"
        write_lf(note, before)
        restore = "key 13 0" if mode != 84 else "at-button Restore Removed Text\nclick 1"
        steps = f"""open {note}
size 860 500
private-paste ready
say
wait-for-writer
reader-idle
menu {mode}
reader-idle
at-button Show Removed Text
removal-state true true false
click 1
key 27 0
removal-state false false false
menu 316
reader-idle
at-button Show Removed Text
removal-state true true true
at-button Copy Removed Text
click 1
say
key 27 0
removal-state false false true
source-bytes At␠the␠new␠pier␠today.␊
at-button Show Removed Text
click 1
{restore}
reader-idle
source-bytes At␠the␠old␠pier␠today.␊
menu 52
reader-idle
menu 7
"""
        code, out = run(root, steps, actions=[("copied [ready]", lambda: atomic_write(note, after))])
        assert code == 0 and "copied [old]" in out, (mode, out)
        assert note.read_bytes().decode("utf-8") == before


def removal_escape_keeps_editor_selection(root):
    for mode in (59, 84):
        note = root / f"edit-{mode}.md"
        write_lf(note, "At the old pier today.\n")
        steps = f"""open {note}
private-paste ready
say
wait-for-writer
reader-idle
menu {mode}
writing-select 3 3
menu 316
reader-idle
at-button Show Removed Text
click 1
key 27 0
removal-state false false true
writing-state 3,3,false At␠the␠new␠pier␠today.␊
type X
writing-state 4,4,false At␠Xthe␠new␠pier␠today.␊
git-state false 0 0 0 []
menu 54
source-bytes At␠the␠new␠pier␠today.␊
menu 7
"""
        code, out = run(root, steps, actions=[("copied [ready]", lambda: atomic_write(note, "At the new pier today.\n"))])
        assert code == 0, (mode, out)
        assert note.read_bytes().decode("utf-8") == "At the new pier today.\n"


def removal_refresh(root):
    note = root / "refresh.md"
    write_lf(note, "At the old pier today.\n")
    steps = f"""open {note}
private-paste first
say
wait-for-writer
reader-idle
menu 316
reader-idle
at-button Show Removed Text
click 1
removal-state true true true
private-paste clear
say
private-paste again
say
wait-for-writer
reader-idle
source-bytes At␠the␠west␠pier␠today.␊
removal-state false false true
at-button Show Removed Text
removal-state true true true
key 27 0
menu 7
"""
    code, out = run(root, steps, actions=[
        ("copied [first]", lambda: atomic_write(note, "At the new pier today.\n")),
        ("copied [clear]", lambda: (root / ".writer-done").unlink(missing_ok=True), False),
        ("copied [again]", lambda: atomic_write(note, "At the west pier today.\n")),
    ])
    assert code == 0, out


def removals_never_reach_output(root):
    for tag in (45, 46, 47):  # Headless print dispatch, PDF, HTML.
        note = root / f"ferry-{tag}.md"
        write_lf(note, "Meet beside the obsolete pier today.\n\nCancelled sailing.\n\nSee you there.\n")
        now = "Meet beside the northern pier today.\n\nSee you there.\n"
        steps = f"""open {note}
private-paste ready
say
wait-for-writer
reader-idle
menu 316
reader-idle
at-button Show Removed Text
removal-state true true true
key 27 0
menu {tag}
reader-idle
menu 7
"""
        code, out = run(root, steps, actions=[("copied [ready]", lambda: atomic_write(note, now))], output=True)
        assert code == 0, (tag, out)
        if tag == 45:
            assert "print: " in out, out
            body = out.split("print: ", 1)[1]
        elif tag == 46:
            body = subprocess.check_output(["pdftotext", root / "result1.pdf", "-"], text=True)
        else:
            body = (root / "result1.html").read_text()
        assert "northern" in body and "obsolete" not in body and "Cancelled" not in body, (tag, body[:500])
        assert note.read_bytes().decode("utf-8") == now


def change_navigation_keys_and_offscreen_read_and_split(root):
    # WATCH-90 (change counter & No changes), WATCH-92 (Cmd+Opt+Down/Up wrap),
    # WATCH-93 (offscreen change counts & jump in Read and split preview).
    note = root / "long.md"
    other = root / "other.md"
    write_lf(other, "# Other\n\nCompanion tab for split preview.\n")
    paras = [f"Paragraph {i:03d} with steady prose for scrolling verification." for i in range(1, 91)]
    write_lf(note, "\n\n".join(paras) + "\n")

    modified = list(paras)
    modified[0] = "Paragraph 001 with CHANGED top prose for scrolling verification."
    modified[-1] = "Paragraph 090 with CHANGED bottom prose for scrolling verification."

    steps = (
        f"open {other}\n"
        f"open {note}\n"
        "private-paste ready\n"
        "say\n"
        "wait-for-writer\n"
        "reader-idle\n"
        # Top change is visible, bottom change is offscreen below (WATCH-93).
        "offscreen-changes 0 1\n"
        "jump-offscreen below\n"
        "offscreen-changes 1 0\n"
        "jump-offscreen above\n"
        "offscreen-changes 0 1\n"
        # Cmd+Opt+Down (63233, mods=5) cycles and wraps; Cmd+Opt+Up (63232, mods=5) wraps back (WATCH-90, WATCH-92).
        "key 63233 5\n"
        "say\n"
        "key 63233 5\n"
        "say\n"
        "key 63233 5\n"
        "say\n"
        "key 63232 5\n"
        "say\n"
        # Verify split preview shows offscreen counts and jumps for the changed note (WATCH-93).
        "menu 108\n"
        "menu 92\n"
        "menu 93\n"
        "offscreen-changes 0 1\n"
        "jump-offscreen below\n"
        "offscreen-changes 1 0\n"
        "menu 7\n"
    )

    def rewrite():
        atomic_write(note, "\n\n".join(modified) + "\n")

    code, out = run(root, steps, actions=[("copied [ready]", rewrite)])
    assert code == 0, out
    assert "toast [Change 1 of 2]" in out, out
    assert "toast [Change 2 of 2]" in out, out


def watch_unrelated_streaming_and_unavailable(root):
    # WATCH-64 (unavailable note skips sibling scan, follows rename/recreate),
    # WATCH-65 (watch works before first paint),
    # WATCH-72 (hidden and visible tabs settle streaming writes without torn text),
    # WATCH-75 (missing/unavailable note recovers cleanly when recreated),
    # WATCH-76 (unrelated sibling file writes produce zero spurious changes).
    visible = root / "visible.md"
    hidden = root / "hidden.md"
    sibling = root / "unrelated.md"
    moved_away = root / "temp-moved.md"

    write_lf(visible, "Visible start.\n")
    write_lf(hidden, "Hidden start.\n")

    steps = (
        f"open {hidden}\n"
        f"open {visible}\n"
        "private-paste phase1\n"
        "say\n"
        "wait-for-writer\n"
        "reader-idle\n"
        # Unrelated sibling write must produce zero changes on visible.md (WATCH-76).
        "git-state false 0 0 0 []\n"
        "private-paste phase2\n"
        "say\n"
        "wait-for-writer\n"
        "reader-idle\n"
        "reader-idle\n"
        # Both visible and hidden must have the complete final streamed line (WATCH-72).
        "source-bytes Visible␠start.␊chunk-1␠chunk-2␠chunk-3␠chunk-4␊\n"
        "menu 108\n"
        "reader-idle\n"
        "source-bytes Hidden␠start.␊hidden-1␠hidden-2␠hidden-3␠hidden-4␊\n"
        "menu 109\n"
        # Move visible.md out of the way, write an unrelated sibling, then move visible.md back (WATCH-64, WATCH-75).
        "private-paste phase3\n"
        "say\n"
        "wait-for-writer\n"
        "reader-idle\n"
        "private-paste phase4\n"
        "say\n"
        "wait-for-writer\n"
        "reader-idle\n"
        "source-bytes Visible␠start.␊chunk-1␠chunk-2␠chunk-3␠chunk-4␊restored␊\n"
        "menu 7\n"
    )

    done = root / ".writer-done"

    def write_sibling():
        done.unlink(missing_ok=True)
        write_lf(sibling, "Unrelated noise in the same directory.\n")

    def stream_both():
        done.unlink(missing_ok=True)
        with visible.open("a", encoding="utf-8", newline="\n") as vf, hidden.open("a", encoding="utf-8", newline="\n") as hf:
            for i in range(1, 5):
                sep = " " if i > 1 else ""
                vf.write(f"{sep}chunk-{i}")
                vf.flush()
                hf.write(f"{sep}hidden-{i}")
                hf.flush()
                time.sleep(0.025)
            vf.write("\n")
            hf.write("\n")

    def delete_and_write_sibling():
        done.unlink(missing_ok=True)
        visible.rename(moved_away)
        write_lf((root / "another-sibling.md"), "Must not be adopted as visible.md.\n")

    def recreate_visible():
        done.unlink(missing_ok=True)
        write_lf(moved_away, moved_away.read_text(encoding="utf-8") + "restored\n")
        moved_away.rename(visible)

    code, out = run(
        root,
        steps,
        actions=[
            ("copied [phase1]", write_sibling),
            ("copied [phase2]", stream_both),
            ("copied [phase3]", delete_and_write_sibling),
            ("copied [phase4]", recreate_visible),
        ],
    )
    assert code == 0, out


def git_head_compare_toggle_reasons_and_move_reset(root):
    # WATCH-19 (compare with HEAD without writing git state),
    # WATCH-20 (untracked & outside-repo disable with reason),
    # WATCH-22 (live HEAD watch refreshes after commit),
    # WATCH-23 (toggle off returns to watch mode with current changes seen),
    # WATCH-57 (opening a tracked file never invokes Git),
    # WATCH-89 (Move resets git_compare and baseline),
    # WATCH-90 (reports No changes and unavailable reasons).
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "-b", "main")
    tracked = repo / "tracked.md"
    write_lf(tracked, "Heading\n\nOriginal committed sentence here.\n")
    git(repo, "add", "tracked.md")
    git(repo, "commit", "-m", "init")

    # Modify tracked.md in working tree before opening (single-word edit for exact 1/1/1 counts).
    write_lf(tracked, "Heading\n\nUpdated committed sentence here.\n")
    untracked = repo / "untracked.md"
    write_lf(untracked, "Not committed yet.\n")
    outside = root / "outside.md"
    write_lf(outside, "Outside any git repository.\n")
    moved = repo / "moved.md"

    git_dir_before = sorted(str(p.relative_to(repo / ".git")) for p in (repo / ".git").rglob("*"))

    steps = (
        f"open {tracked}\n"
        # WATCH-57: Opening a tracked file must NOT turn on git_compare or show changes.
        "git-state false 0 0 0 []\n"
        # WATCH-19: Toggle Compare with Git HEAD (menu 317) -> shows marks/word_marks/removals.
        "menu 317\n"
        "reader-idle\n"
        "git-state true 1 1 1 []\n"
        # WATCH-23: Toggle off -> returns to watch mode with current changes seen.
        "menu 317\n"
        "git-state false 0 0 0 []\n"
        # Turn back on, switch away after > 1 s visible and return -> Git compare marks must persist!
        "menu 317\n"
        "reader-idle\n"
        "git-state true 1 1 1 []\n"
        "notice-idle\n"
        f"open {outside}\n"
        f"open {tracked}\n"
        "reader-idle\n"
        "git-state true 1 1 1 []\n"
        # Commit working tree change -> live HEAD watch updates to No changes (WATCH-22, 90).
        "private-paste commit-now\n"
        "say\n"
        "wait-for-writer\n"
        "reader-idle\n"
        "reader-idle\n"
        "say\n"
        "git-state true 0 0 0 []\n"
        # WATCH-89: Move resets git_compare to false.
        f"panel {moved}\n"
        "menu 75\n"
        "reader-idle\n"
        "git-state false 0 0 0 []\n"
        # WATCH-20, WATCH-90: Untracked file disables comparison with reason.
        f"open {untracked}\n"
        "menu 317\n"
        "reader-idle\n"
        "git-state false 0 0 0 [This file is untracked.]\n"
        # WATCH-20, WATCH-90: Outside-repo file disables comparison with reason.
        f"open {outside}\n"
        "menu 317\n"
        "reader-idle\n"
        "git-state false 0 0 0 [This file is not in a Git repository.]\n"
        "menu 7\n"
    )

    def commit_change():
        # Verify read-only compare left .git untouched before our test commit (WATCH-19).
        git_dir_mid = sorted(str(p.relative_to(repo / ".git")) for p in (repo / ".git").rglob("*"))
        assert git_dir_mid == git_dir_before, (git_dir_mid, git_dir_before)
        git(repo, "add", "tracked.md")
        git(repo, "commit", "-m", "update")

    code, out = run(root, steps, actions=[("copied [commit-now]", commit_change)])
    assert code == 0, out
    assert "toast [No changes]" in out, out
    assert moved.exists() and not tracked.exists()


def main():
    tests = [
        removal_popup_copy_restore_escape_and_lock,
        removal_pointer_and_keyboard,
        removal_escape_keeps_editor_selection,
        removal_refresh,
        removals_never_reach_output,
        change_navigation_keys_and_offscreen_read_and_split,
        watch_unrelated_streaming_and_unavailable,
        git_head_compare_toggle_reasons_and_move_reset,
    ]
    for fn in tests:
        td_kwargs = {"prefix": f"sm-watch-words-git-{fn.__name__}-"}
        if fn is git_head_compare_toggle_reasons_and_move_reset:
            # Ensure outside.md is truly outside any enclosing Git worktree even when TMPDIR is in build/tmp.
            cur = Path(tempfile.gettempdir()).resolve()
            if any((p / ".git").exists() for p in (cur, *cur.parents)):
                td_kwargs["dir"] = "/tmp"
        with tempfile.TemporaryDirectory(**td_kwargs) as d:
            fn(Path(d).resolve())
            print(f"ok: {fn.__name__}")


if __name__ == "__main__":
    main()
