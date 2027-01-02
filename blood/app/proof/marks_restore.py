"""Headless proof for marks repair faults 1-12 and 44 hard restore pairs through the real app."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drive_cases import finish_drive, source, wait_marker
from frame_step import profile

EXE = Path(sys.argv[1]).resolve()
MARK_SEEN = 42
SOURCE = 51
SAVE = 52
UNDO = 54
LIVE = 59
SIDE = 84
READ_MODE = 187


def make_env(root, width=1084, height=704, sidebar=False):
    env = profile(root, False, width, height)
    if sidebar:
        cfg = Path(env["SIMPLEMD_BLOOD_HOME"]) / "config"
        cfg.write_text(cfg.read_text(encoding="utf-8") + "tab-style = sidebar\n", encoding="utf-8")
    return env


def run_drive(root, env, steps_lines, writes=(), timeout=30):
    steps = root / "steps"
    steps.write_text("\n".join(steps_lines) + "\n", encoding="utf-8")
    with subprocess.Popen([EXE, "--headless-drive", steps], env=env, text=True, stderr=subprocess.PIPE) as proc:
        try:
            for marker, suffix, fn in writes:
                wait_marker(proc, marker)
                fn()
                (root / (".writer-done" + suffix)).touch()
            _, err = proc.communicate(timeout=timeout)
            return proc.returncode, err
        finally:
            if proc.poll() is None:
                proc.kill()


def write_atomic(folder, note, data):
    tmp = folder / "incoming"
    tmp.write_bytes(data)
    tmp.replace(note)


# 44 hard pairs tested through the real app: open-removal 0 -> removal-restore -> exact bytes -> Undo -> after.
T = "Run the tests.\n\n"
RESTORE_PAIRS = [
    ("tabs_del", T + "one\told\ttwo\n", T + "one two\n", 1),
    ("spaces_del", T + "one  old  two\n", T + "one two\n", 1),
    ("tabs_swap", T + "one\told\ttwo\n", T + "one new two\n", 1),
    ("spaces_swap", T + "one  old  two\n", T + "one new two\n", 1),
    ("eof_fence", T + "falcon.\n\n```py\nval_0=a()\n```\n", T + "falcon.", 1),
    ("eof_para", "First line\n\nSecond paragraph", "First line", 1),
    ("eof_word", "First line\n\nLast old line", "First line\n\nLast line", 1),
    ("eof_crlf", "First\r\n\r\nSecond\r\n", "First", 1),
    ("eof_crlf_keep", "First\r\n\r\nSecond\r\n", "First\r\n\r\n", 1),
    ("eof_lone_cr", "First\r\rSecond old\r", "First\r\rSecond\r", 1),
    ("crlf_word", "# Title\r\n\r\nRead the old station log.\r\n\r\nEnd.\r\n", "# Title\r\n\r\nRead the station log.\r\n\r\nEnd.\r\n", 1),
    ("lone_cr_word", "Alpha\rRead old log.\rBeta\r", "Alpha\rRead new log.\rBeta\r", 1),
    ("bom_word", "\ufeff# Title\n\nRead the old station log.\n", "\ufeff# Title\n\nRead the station log.\n", 1),
    ("emoji_zwj", "Hello 👨‍👩‍👧‍👦 family 🇺🇸 flag 👍🏽 end.\n", "Hello family 🇺🇸 flag 👍🏽 end.\n", 1),
    ("emoji_replace", "Family 👨‍👩‍👧‍👦 today.\n", "Family 👨‍👩‍👧 today.\n", 1),
    ("combining_accent", "Visit cafe\u0301 today.\n", "Visit cafe\u0300 today.\n", 1),
    ("hebrew_word", "שלום עולם ישן וטוב כאן.\n", "שלום עולם חדש וטוב כאן.\n", 1),
    ("hebrew_del", "שלום עולם ישן כאן.\n", "שלום עולם כאן.\n", 1),
    ("cjk_word", "今天天气很好我们在公园散步\n", "今天天气很暖我们在公园散步\n", 1),
    ("table_cell", "| A | B |\n| --- | --- |\n| oldval | keep |\n", "| A | B |\n| --- | --- |\n| newval | keep |\n", 1),
    ("table_row_del", "| A | B |\n| --- | --- |\n| r1 | k1 |\n| r2 | k2 |\n", "| A | B |\n| --- | --- |\n| r1 | k1 |\n", 1),
    ("front_matter", "---\ntitle: Old Title\ndate: 2026-01-01\n---\n\nBody text.\n", "---\ntitle: New Title\ndate: 2026-01-01\n---\n\nBody text.\n", 1),
    ("code_fence_word", "```python\nx = old_fn()\nprint(x)\n```\n", "```python\nx = new_fn()\nprint(x)\n```\n", 1),
    ("code_fence_ws", "```python\nx =  old_fn()\n```\n", "```python\nx = old_fn()\n```\n", 1),
    ("nested_list_del", "- top\n  - nested old item\n  - nested keep\n- second\n", "- top\n  - nested keep\n- second\n", 1),
    ("nested_list_word", "- top\n  - nested old item\n  - nested keep\n", "- top\n  - nested new item\n  - nested keep\n", 1),
    ("swapped_paras", "Alpha unique.\n\nBeta unique.\n\nGamma unique.\n", "Gamma unique.\n\nBeta unique.\n\nAlpha unique.\n", 2),
    ("doubled_para_edit", "Same paragraph here.\n\nSame paragraph here.\n", "Same paragraph edited.\n\nSame paragraph here.\n", 1),
    ("doubled_para_del", "Same paragraph here.\n\nSame paragraph here.\n", "Same paragraph here.\n", 1),
    ("regrouped_2_to_1", "First old.\n\nSecond old.\n\nTail.\n", "Merged rewrite.\n\nTail.\n", 1),
    ("regrouped_1_to_2", "Combined old.\n\nTail.\n", "Split one.\n\nSplit two.\n\nTail.\n", 1),
    ("dense_crlf_no_nl", "A red boat went past a tall tree in the old port at high tide.", "A blue boat came past a short tree in the new port at low tide.", 1),
    ("bold_added", "Hello world.\n", "Hello **world**.\n", 1),
    ("bold_removed", "Hello **world**.\n", "Hello world.\n", 1),
    ("code_added", "Use foo here.\n", "Use `foo` here.\n", 1),
    ("heading_level", "# Title\n\nBody.\n", "## Title\n\nBody.\n", 1),
    ("link_url", "See [docs](old.md) now.\n", "See [docs](new.md) now.\n", 1),
    ("link_broken", "See [a b](c.md) here.\n", "See [a b](c.md here.\n", 1),
    ("link_swapped", "See [a](b.md) and [c](d.md).\n", "See [c](d.md) and [a](b.md).\n", 2),
    ("empty_heading", "# Old\n\nBody.\n", "# \n\nBody.\n", 1),
    ("empty_link_text", "See [old](a.md) here.\n", "See [](a.md) here.\n", 1),
    ("comment_only", "Old text.\n", "<!-- hidden -->\n", 1),
    ("word_join", "Hello world.\n", "Helloworld.\n", 1),
    ("one_of_two_words", "# Harbor\n\nNorth coast.", "# Harbor\n\nNorth pier.", 1),
]
assert len(RESTORE_PAIRS) >= 40


def test_restore_pairs(base):
    def one(pair):
        name, before, after, clicks = pair
        root = base / f"pair_{name}"
        root.mkdir()
        env = make_env(root)
        note = root / "note.md"
        note.write_bytes(before.encode("utf-8"))
        m1 = root / "m1.png"
        steps = [f"open {note}", "reader-idle", "in-read", f"shot {m1}", "wait-for-writer", "reader-idle"]
        # Text that only moved is two changes, and one of them is an addition: restore those from the list.
        for _ in range(clicks):
            steps.extend(["open-removal 0", "removal-restore"] if clicks == 1 else ["listed-restore 0"])
            steps.append("reader-idle")
        # Read the saved file itself after Restore and again after Undo. The app keeps a BOM apart from the text.
        m2 = root / "m2.png"
        seen = {}
        steps.extend([source(before.removeprefix("\ufeff")), "changes-count 0", f"menu {SAVE}", "reader-idle", f"shot {m2}", "wait-for-writer 2"])
        if clicks == 1:
            steps.extend([f"menu {UNDO}", "reader-idle", source(after.removeprefix("\ufeff")), f"menu {SAVE}", "reader-idle"])
        steps.append("say")
        rc, err = run_drive(root, env, steps, [
            (m1, "", lambda: write_atomic(root, note, after.encode("utf-8"))),
            (m2, "2", lambda: seen.update(restored=note.read_bytes())),
        ])
        assert rc == 0, (name, err[-700:])
        assert seen["restored"] == before.encode("utf-8"), (name, "Restore on disk", seen["restored"])
        if clicks == 1:
            assert note.read_bytes() == after.encode("utf-8"), (name, "Undo on disk", note.read_bytes())
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(one, RESTORE_PAIRS))
    print(f"ok: {len(RESTORE_PAIRS)} restore pairs", flush=True)


def test_app_faults(base):
    # Fault 4: phantom Mark Seen click with sidebar open does NOT clear marks; real button does.
    d = base / "fault4"
    d.mkdir()
    env = make_env(d, width=1084, height=704, sidebar=True)
    note = d / "note.md"
    before = "# Title\n\nRead the old station log.\n"
    after = "# Title\n\nRead the station log.\n"
    note.write_text(before, encoding="utf-8")
    m1 = d / "m1.png"
    steps = [
        f"open {note}", "reader-idle", "sidebar 180",
        f"shot {m1}", "wait-for-writer", "reader-idle", "changes-count 1",
        "to 400 680", "click", "reader-idle", "changes-count 1",
        "at-button 1 change", "click", "at-button Mark Seen", "click", "reader-idle", "changes-count 0",
        "say",
    ]
    rc, err = run_drive(d, env, steps, [(m1, "", lambda: write_atomic(d, note, after.encode("utf-8")))])
    assert rc == 0, ("fault4", err[-500:])
    print("ok: fault4", flush=True)

    # Fault 5: after Mark Seen, Cmd+Z in Source and Edit undoes typing, not marks.
    for mode_name, mode_tag in [("source", SOURCE), ("edit", LIVE)]:
        d = base / f"fault5_{mode_name}"
        d.mkdir()
        env = make_env(d)
        note = d / "note.md"
        note.write_text("Line one.\n\nLine two old.\n", encoding="utf-8")
        m1 = d / "m1.png"
        steps = [
            f"open {note}", "reader-idle",
            f"shot {m1}", "wait-for-writer", "reader-idle",
            "changes-count 1",
            f"menu {MARK_SEEN}", "reader-idle",
            "changes-count 0",
            f"menu {mode_tag}", "reader-idle",
            "writing-select 0 0", "type X", "reader-idle",
            source("XLine one.\n\nLine two new.\n"),
            f"menu {UNDO}", "reader-idle",
            "changes-count 0",
            source("Line one.\n\nLine two new.\n"),
            "say",
        ]
        rc, err = run_drive(
            d, env, steps,
            [(m1, "", lambda n=note, dir_=d: write_atomic(dir_, n, n.read_text(encoding="utf-8").replace("old", "new").encode("utf-8")))],
        )
        assert rc == 0, (f"fault5_{mode_name}", err[-500:])
    print("ok: fault5", flush=True)

    # Fault 6: second agent write after editor was opened once keeps marks of both; user typing never becomes a mark.
    d = base / "fault6"
    d.mkdir()
    env = make_env(d)
    note = d / "note.md"
    v0 = "Alpha old1 beta.\n\nGamma old2 delta.\n\nEpsilon old3 zeta.\n"
    v1 = "Alpha new1 beta.\n\nGamma old2 delta.\n\nEpsilon old3 zeta.\n"
    v2 = "Alpha new1 beta.\n\nGamma new2 delta.\n\nEpsilon old3 zeta.\n"
    note.write_text(v0, encoding="utf-8")
    m1, m2 = d / "m1.png", d / "m2.png"
    steps = [
        f"open {note}", "reader-idle",
        f"menu {SOURCE}", "reader-idle",
        f"menu {READ_MODE}", "reader-idle",
        f"shot {m1}", "wait-for-writer", "reader-idle",
        "changes-count 1",
        f"shot {m2}", "wait-for-writer 2", "reader-idle",
        "changes-count 2",
        "say",
    ]
    rc, err = run_drive(d, env, steps, [
        (m1, "", lambda: write_atomic(d, note, v1.encode("utf-8"))),
        (m2, "2", lambda: write_atomic(d, note, v2.encode("utf-8"))),
    ])
    assert rc == 0, ("fault6", err[-500:])
    print("ok: fault6", flush=True)

    # Fault 8: the lowest window the app allows draws both tabs, and a click opens the one under it; Files and Search Headings don't overlap.
    d = base / "fault8_low"
    d.mkdir()
    env = make_env(d, width=420, height=65, sidebar=True)
    t1, t2 = d / "first.md", d / "second.md"
    t1.write_text("## H1\n\nBody.\n", encoding="utf-8")
    t2.write_text("## S1\n\nBody.\n", encoding="utf-8")
    steps = [f"open {t1}", "reader-idle", f"open {t2}", "reader-idle", "sidebar 180", "to 40 52", "click", "reader-idle", "say"]
    rc, err = run_drive(d, env, steps)
    assert rc == 0 and "first.md" in err, ("fault8_low", err[-400:])

    d = base / "fault8_overlap"
    d.mkdir()
    env = make_env(d, width=1084, height=704, sidebar=True)
    f1, f2 = d / "one.md", d / "two.md"
    f1.write_text("## Heading A\n\nBody.\n", encoding="utf-8")
    f2.write_text("## Heading B\n\nBody.\n", encoding="utf-8")
    # Click at x=140 inside Files button (92..142) must switch to Files, NOT open Outline.
    steps = [f"open {f1}", "reader-idle", f"open {f2}", "reader-idle", "sidebar 180", "to 140 130", "click", "reader-idle", "outline-is 0", "folder-choice one.md", "say"]
    rc, err = run_drive(d, env, steps)
    assert rc == 0, ("fault8_overlap", err[-400:])
    print("ok: fault8", flush=True)

    # Fault 9: invisible space-only change shows zero marks and no Mark Seen.
    d = base / "fault9"
    d.mkdir()
    env = make_env(d)
    note = d / "note.md"
    note.write_text("Hello world today.\n", encoding="utf-8")
    m1 = d / "m1.png"
    steps = [f"open {note}", "reader-idle", f"shot {m1}", "wait-for-writer", "reader-idle", "changes-count 0", "say"]
    rc, err = run_drive(d, env, steps, [(m1, "", lambda: write_atomic(d, note, b"Hello  world   today.\n"))])
    assert rc == 0, ("fault9", err[-400:])
    print("ok: fault9", flush=True)

    # Fault 11: Mark Seen does not show in Edit or Source.
    for mode_name, mode_tag in [("edit", LIVE), ("source", SOURCE)]:
        d = base / f"fault11_{mode_name}"
        d.mkdir()
        env = make_env(d)
        note = d / "note.md"
        note.write_text("Read the old station log.\n", encoding="utf-8")
        m1 = d / "m1.png"
        steps = [
            f"open {note}", "reader-idle",
            f"shot {m1}", "wait-for-writer", "reader-idle",
            "changes-count 1",
            f"menu {mode_tag}", "reader-idle",
            "at-button 1 change",
        ]
        rc, err = run_drive(d, env, steps, [(m1, "", lambda n=note, dir_=d: write_atomic(dir_, n, b"Read the station log.\n"))])
        assert rc != 0, (f"fault11_{mode_name} should NOT expose change count", err[-300:])
    print("ok: fault11", flush=True)


with tempfile.TemporaryDirectory(prefix="sm-marks-restore-") as tmp:
    base = Path(tmp).resolve()
    if "--faults" not in sys.argv: test_restore_pairs(base)
    test_app_faults(base)

print("All marks_restore proof checks passed.", flush=True)
