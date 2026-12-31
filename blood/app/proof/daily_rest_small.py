"""Headless proof for NAV-31, NAV-58, LIVE-25, TAB-74, CLIP-50, and SPELL-20."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unicodedata

assert os.environ["MAC_SLOT_HELD"]
exe = Path(sys.argv[1]).resolve()
blood_root = Path(__file__).resolve().parents[2]
png = (blood_root / "spikes/page/moon.png").read_bytes()

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root / "profile"
    home.mkdir()
    (home / "config").write_text("autosave = false\n")
    env = dict(
        os.environ,
        SIMPLEMD_BLOOD_HOME=str(home),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
        SIMPLEMD_BLOOD_DRAW="cpu",
    )
    steps = root / "steps"

    def run_sync(actions, on_ready, *args):
        ready = root / "sync-ready.png"
        done = root / ".writer-done"
        ready.unlink(missing_ok=True)
        done.unlink(missing_ok=True)
        steps.write_text("\n".join(actions).replace("@READY@", str(ready)))
        with subprocess.Popen([exe, "--headless-drive", steps, *args], env=env, stderr=subprocess.PIPE, text=True) as proc:
            until = time.monotonic() + 12
            while not ready.exists():
                assert proc.poll() is None and time.monotonic() < until, proc.stderr.read() if proc.poll() is not None else "timeout waiting ready"
                time.sleep(0.01)
            on_ready()
            time.sleep(0.25)
            done.touch()
            err = proc.stderr.read()
            assert proc.wait(timeout=12) == 0 and "FAILED" not in err, err[-700:]
            return err

    # ------------------------------------------------------------------
    # 1. NAV-31 & NAV-58: Reload holds passage across rewrite (and prefers later neighbor),
    #    and Next Change jumps to the changed list item.
    # ------------------------------------------------------------------
    nav_note = root / "Passage.md"
    blocks = [
        "# Top\n\n- Alpha item\n- Beta item\n- Gamma item",
        *[f"## Section{i}Anchor\n\nDetails for section {i} along the coast." for i in range(1, 70)],
    ]
    nav_note.write_text("\n\n".join(blocks) + "\n")

    def rewrite_nav():
        updated = list(blocks)
        updated[0] = "# Top\n\nAdded intro line.\n\n- Alpha item\n- BetaChanged item\n- Gamma item"
        updated[68] = "## Section68Anchor\n\nTail modified."
        nav_note.write_text("\n\n".join(updated) + "\n")

    run_sync(
        [
            "reader-idle",
            "at Section35Anchor",
            "shot @READY@",
            "wait-for-writer",
            "menu 4",
            "reader-idle",
            "at Section35Anchor",
            "menu 90",
            "reader-idle",
            "say",
            "at Tail",
            "menu 90",
            "reader-idle",
            "at BetaChanged",
        ],
        rewrite_nav,
        f"{nav_note}#section35anchor",
    )
    print("NAV-31 passed: reload held reading passage and Next Change jumped to changed list item.", flush=True)

    # NAV-58: Rewrite removes the current block while neighbors at distance 1 survive -> prefers later neighbor!
    tie_note = root / "Tie.md"
    tie_blocks = [f"## Passage{i}Unique\n\nHarbor note {i}." for i in range(60)]
    tie_note.write_text("\n\n".join(tie_blocks) + "\n")

    def rewrite_tie():
        updated = list(tie_blocks)
        updated[0] = "Preamble added.\n\nExtra paragraph.\n\n## Passage0Changed\n\nHarbor note 0."
        updated[30] = "## ReplacedMiddle\n\nCompletely replaced middle passage."
        updated[59] = "## Passage59Tail\n\nTail changed."
        tie_note.write_text("\n\n".join(updated) + "\n")

    run_sync(
        [
            "reader-idle",
            "at Passage30Unique",
            "shot @READY@",
            "wait-for-writer",
            "menu 4",
            "reader-idle",
            "at Passage31Unique",
            "scroll -1400",
            "reader-idle",
            "off-page Passage31Unique",
            "menu 4",
            "reader-idle",
            "off-page Passage31Unique",
        ],
        rewrite_tie,
        f"{tie_note}#passage30unique",
    )
    print("NAV-58 passed: reload matched later surviving neighbor on equal-distance tie and respected user scroll.", flush=True)

    # A complete rewrite has no surviving anchor. Stay at the old scroll offset.
    whole = root / "Whole.md"
    whole.write_text("\n\n".join(f"## Before{i}" for i in range(90)))
    log = run_sync(["reader-idle", "at Before45", "say", "shot @READY@", "wait-for-writer",
                    "menu 4", "reader-idle", "say", "at After45"],
                   lambda: whole.write_text("\n\n".join(f"## After{i}" for i in range(90))),
                   f"{whole}#before45")
    offsets = [float(line.split(" offset ")[1].split()[0]) for line in log.splitlines()
               if "file Whole.md ready true offset " in line]
    assert len(offsets) == 2 and offsets[0] > 0 and abs(offsets[0]-offsets[1]) <= 1, offsets

    # ------------------------------------------------------------------
    # 2. LIVE-25 & TAB-74: Moving a document invalidates Live resource URLs
    #    without changing source and keeps editor state attached to the tab.
    # ------------------------------------------------------------------
    old_dir = root / "folder_a"
    new_dir = root / "folder_b"
    old_dir.mkdir()
    new_dir.mkdir()
    (new_dir / "logo.png").write_bytes(png)
    live_note = old_dir / "Live.md"
    live_note.write_text("![Logo](./logo.png)\n\nEnd\n")
    moved_note = new_dir / "Live.md"

    def move_live():
        os.rename(live_note, moved_note)

    run_sync(
        [
            f"open {live_note}",
            "menu 59",
            "reader-idle",
            "no-image",
            "writing-select 21 24",
            "shot @READY@",
            "wait-for-writer",
            "reader-idle",
            "reader-idle",
            f"pane-path {moved_note}",
            "carets 21,24",
            "source-bytes ![Logo](./logo.png)␊␊End␊",
            "inside-image",
        ],
        move_live,
    )
    print("LIVE-25 & TAB-74 passed: moving document updated Live resource URLs and preserved editor state.", flush=True)

    # ------------------------------------------------------------------
    # 3. CLIP-50: Multi-image drop distinguishes partial vs total failures
    # ------------------------------------------------------------------
    clip_dir = root / "clip50"
    clip_dir.mkdir()
    clip_note = clip_dir / "Clip.md"
    clip_note.write_text("Keep")
    good_png = root / "good50.png"
    good_png.write_bytes(png)
    bad1 = root / "bad1.sh"
    bad1.write_bytes(png)
    bad2 = root / "bad2.sh"
    bad2.write_bytes(png)
    steps.write_text("\n".join([
        f"open {clip_note}",
        "menu 51",
        "writing-select 0 0",
        f"image-drop {good_png}|{bad1}",
        "notice-is Couldn't add all images.",
        "image-link assets/Clip-",
        "menu 54",
        "source-bytes Keep",
        f"image-drop {bad1}|{bad2}",
        "notice-is Couldn't add images.",
        "source-bytes Keep",
    ]))
    r = subprocess.run([exe, "--headless-drive", steps], env=env, capture_output=True, text=True, timeout=15)
    assert r.returncode == 0 and "FAILED" not in r.stderr, r.stderr[-500:]
    print("CLIP-50 passed: partial and total multi-image drop failures distinguished cleanly.", flush=True)

    # ------------------------------------------------------------------
    # 4. SPELL-20: Watcher receives changes when opened under another case/Unicode spelling
    # ------------------------------------------------------------------
    spell_dir = root / "spell20"
    spell_dir.mkdir()
    cases = [
        ("case", "README.md", "readme.md"),
        ("unicode", unicodedata.normalize("NFD", "café-notes.md"), unicodedata.normalize("NFC", "café-notes.md")),
    ]
    checked_spell = 0
    for label, stored, spelled in cases:
        real_path = spell_dir / stored
        opened_path = spell_dir / spelled
        real_path.write_text("InitialSpellToken\n")
        if not opened_path.exists():
            continue
        checked_spell += 1

        def update_stored(rp=real_path):
            swap = rp.with_suffix(".swap")
            swap.write_text("SwappedSpellToken\n")
            os.rename(swap, rp)

        run_sync(
            [
                f"open {opened_path}",
                "reader-idle",
                "at InitialSpellToken",
                "shot @READY@",
                "wait-for-writer",
                "reader-idle",
                "reader-idle",
                "at SwappedSpellToken",
            ],
            update_stored,
        )
    assert checked_spell >= 1, "Expected case-insensitive or Unicode-normalizing APFS volume on macOS"
    print(f"SPELL-20 passed across {checked_spell} alternate-spelling watch cases.", flush=True)
