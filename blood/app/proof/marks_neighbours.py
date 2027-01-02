"""Fault 12 & 13: restoring one change keeps marks, Restore and Undo of every neighbour."""
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drive_cases import finish_drive, source, wait_marker
from frame_step import profile

exe = Path(sys.argv[1]).resolve()
H = "# Station log\n\nNotes for agents.\n\n"
L = (
    "- Never change the original station log.\n"
    "- Use **local time** for every label.\n"
    "- Keep it short.\n\n"
    "## Releases\n\n"
    "Tag the release.\n"
)
A = H + L
B = (
    A.replace("original ", "")
    .replace("**local time**", "**UTC**")
    .replace("Tag the release.", "Tag the release. Tell the harbor office.")
)
P = H + "The red boat went past a tall tree in the old port at high tide today.\n"
Q = P.replace("red", "blue").replace("old", "new")
S2 = H + "First original line.\nSecond local line.\n"
T2 = S2.replace("original ", "").replace("local", "UTC")
TB_A = H + "| Area | Note |\n| --- | --- |\n| North old1 | South old2 |\n"
TB_B = TB_A.replace("old1", "new1").replace("old2", "new2")
LK_A = H + "Check [old harbor](old.md) today.\n"
LK_B = LK_A.replace("old harbor", "new harbor").replace("old.md", "new.md")

CASES = [
    (
        "list",
        A,
        B,
        3,
        B.replace("change the station", "change the original station"),
        2,
        B.replace("change the station", "change the original station").replace("**UTC**", "**local time**"),
        1,
    ),
    (
        "sameline",
        P,
        Q,
        2,
        Q.replace("blue", "red"),
        1,
        P,
        0,
    ),
    (
        "softbreak",
        S2,
        T2,
        2,
        T2.replace("First line", "First original line"),
        1,
        S2,
        0,
    ),
    (
        "table_row",
        TB_A,
        TB_B,
        2,
        TB_B.replace("new1", "old1"),
        1,
        TB_A,
        0,
    ),
    (
        "same_link",
        LK_A,
        LK_B,
        2,
        LK_B.replace("new harbor", "old harbor"),
        1,
        LK_A,
        0,
    ),
]

with tempfile.TemporaryDirectory(prefix="sm-marks-neighbours-") as tmp:
    base = Path(tmp).resolve()
    for name, before, after, n0, mid, n1, done, n2 in CASES:
        root = base / name
        root.mkdir()
        env = profile(root, False, 1100, 760)
        note = root / "AGENTS.md"
        note.write_bytes(before.encode("utf-8"))
        start = root / "first.png"
        rows = [
            f"open {note}",
            "reader-idle",
            "in-read",
            f"shot {start}",
            "wait-for-writer",
            "reader-idle",
            f"changes-count {n0}",
            "at-button Show Removed Text",
            "click",
            "at-button Restore Removed Text",
            "click",
            "reader-idle",
            source(mid),
            f"changes-count {n1}",
            "undo-button shown",
            "menu 52",
            "reader-idle",
            f"shot {root / 'restored.png'}",
            "wait-for-writer 2",
            # Restore the second neighbour too, then Undo it and verify it comes back with its mark.
            "open-removal 0",
            "removal-restore",
            "reader-idle",
            source(done),
            f"changes-count {n2}",
            "undo-button shown",
            "menu 54",
            "reader-idle",
            source(mid),
            f"changes-count {n1}",
            "menu 52",
            "reader-idle",
            "say",
        ]
        steps = root / "steps"
        steps.write_text("\n".join(rows) + "\n", encoding="utf-8")
        with subprocess.Popen([exe, "--headless-drive", steps], env=env, text=True, stderr=subprocess.PIPE) as proc:
            wait_marker(proc, start)
            inc = root / "inc"
            inc.write_bytes(after.encode("utf-8"))
            inc.replace(note)
            (root / ".writer-done").touch()
            wait_marker(proc, root / "restored.png")
            restored = note.read_bytes()
            (root / ".writer-done2").touch()
            finish_drive(proc)
        assert restored == mid.encode("utf-8"), (name, "Restore on disk", restored)
        assert note.read_bytes() == mid.encode("utf-8"), (name, "Undo on disk", note.read_bytes())
        print(f"ok: {name}", flush=True)

print(f"All {len(CASES)} neighbour cases passed.", flush=True)
