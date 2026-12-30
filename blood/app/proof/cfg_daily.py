"""Headless CFG proof covering CFG-20, CFG-53, CFG-118, CFG-133, CFG-139, CFG-17, CFG-03."""
import os
from pathlib import Path
from PIL import Image
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
exe = sys.argv[1]

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    notes = root / "notes"
    notes.mkdir()
    (notes / "Alpha.md").write_text("# Alpha\n\nFirst note with enough text to select.\n")
    (notes / "Beta.md").write_text("# Beta\n\nSecond note.\n")
    (notes / "Gamma.md").write_text("# Gamma\n\nThird note.\n")
    steps = root / "steps"

    def run_drive(home, commands, extra_env=None):
        steps.write_text("\n".join(commands) + "\n")
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home),
                   SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
        if extra_env:
            env.update(extra_env)
        p = subprocess.run([exe, "--headless-drive", steps], env=env,
                           capture_output=True, text=True, timeout=20)
        assert p.returncode == 0, p.stderr[-800:]
        return p.stderr

    # 1. CFG-53: folder-files defaults to true -> sibling list shows sibling Markdown files before any edit;
    #    setting folder-files = false hides/disables sibling list; restoring true brings it back.
    home53 = root / "cfg53"
    home53.mkdir()
    run_drive(home53, [
        f"open {notes}/Alpha.md",
        "menu 37",
        "choices Alpha.md|Beta.md|Gamma.md",
    ])
    (home53 / "config").write_text("folder-files = false\n")
    run_drive(home53, [
        f"open {notes}/Alpha.md",
        "menu 37",
        "choices ",
    ])
    (home53 / "config").write_text("folder-files = true\n")
    run_drive(home53, [
        f"open {notes}/Alpha.md",
        "menu 37",
        "choices Alpha.md|Beta.md|Gamma.md",
    ])

    # 2. CFG-118 & CFG-17: Reading size steps by 2 px within 10..40 px (same commands 8/9 as Aa toolbar menu).
    #    GitHub style shows fixed 16 px and leaves stored reading size intact on return.
    home118 = root / "cfg118"
    home118.mkdir()
    (home118 / "config").write_text("reading-font-size = 12\n")
    run_drive(home118, [
        f"open {notes}/Alpha.md",
        "typography 12 1",
        "menu 8",          # Decrease by 2 -> 10
        "typography 10 1",
        "menu 8",          # Clamped at 10
        "typography 10 1",
        "menu 9",          # Increase by 2 -> 12
        "typography 12 1",
        "menu 9",          # 14
        "typography 14 1",
    ])
    (home118 / "config").write_text("reading-font-size = 38\n")
    run_drive(home118, [
        f"open {notes}/Alpha.md",
        "typography 38 1",
        "menu 9",          # 40
        "typography 40 1",
        "menu 9",          # Clamped at 40
        "typography 40 1",
        "menu 48",         # Toggle GitHub style ON -> fixed 16 px
        "typography 16 1",
        "menu 8",          # Ignored/disabled in GitHub style
        "typography 16 1",
        "menu 48",         # Toggle GitHub style OFF -> restores 40 px
        "typography 40 1",
    ])

    # 3. CFG-20: Tab shows the reader outline. Clicking the page clears it.
    # The system accent still colors selections and the high contrast outline.
    def check_ring(path, paper, ink, points):
        with Image.open(path) as shot:
            image = shot.convert("RGB")
        w, h = image.size
        scale = w // 860
        assert scale > 0 and (w, h) == (860 * scale, 700 * scale)
        for inset in range((points + 1) * scale):
            color = ink if inset < points * scale else paper
            right, bottom = w - inset, h - inset
            edges = [(inset, inset, right, inset + 1), (inset, bottom - 1, right, bottom),
                     (inset, inset, inset + 1, bottom), (right - 1, inset, right, bottom)]
            for edge in edges:
                actual = image.crop(edge).getextrema()
                assert actual == tuple((c, c) for c in color), (path, edge, color, actual)

    for high in (False, True):
        home20 = root / f"cfg20-{high}"
        home20.mkdir()
        idle, keyboard, mouse, back = [home20 / f"{name}.png" for name in ("idle", "tab", "click", "back")]
        env = {"SIMPLEMD_BLOOD_TEST_ACCENT": "1"}
        if high:
            env["SIMPLEMD_BLOOD_TEST_CONTRAST"] = "1"
        run_drive(home20, [
            f"open {notes}/Alpha.md",
            "menu 24",
            f"shot {idle}",
            "key 9 0",
            f"shot {keyboard}",
            "to 160 160",
            "click",
            f"shot {mouse}",
            "menu 51",
            "menu 187",
            "in-read",
            f"shot {back}",
            "menu 13",
            "selection-tint",
            "menu 51",
            "writing-select 0 5",
            "selection-tint",
        ], extra_env=env)
        # Light paper with the link color #26557d at 140/255 in linear light.
        paper = (255, 255, 255) if high else (249, 246, 240)
        ink = (192, 64, 18) if high else (177, 182, 188)
        for image in (idle, mouse):
            check_ring(image, paper, paper, 2)
        for image in (keyboard, back):
            check_ring(image, paper, ink, 2 if high else 1)

    # 4. CFG-10 (every invalid line listed with line numbers in headless Settings details),
    #    CFG-133 (fractional rendering) & CFG-139 (Settings command 97 in headless drive).
    home10 = root / "cfg10"
    home10.mkdir()
    (home10 / "config").write_text(
        "autosave = maybe\nreading-font-size = 19\nbroken\nvim = nope\n"
    )
    run_drive(home10, [
        f"open {notes}/Alpha.md",
        "notice-is 3 config problems. Line 1: Expected true or false for autosave.",
        "config-details 3 config problems. Line 1: Expected true or false for autosave. | Line 3: Expected key = value. | Line 4: Expected true or false for vim.",
    ])

    home133 = root / "cfg133"
    home133.mkdir()
    (home133 / "config").write_text(
        "reading-font-size = 19.6\nreading-line-height = 1.67\ncontent-width = 60.6\n"
        "sidebar-width = 190.5\noutline-rail-levels = 2.5\n"
    )
    run_drive(home133, [
        f"open {notes}/Alpha.md",
        "typography 19.6 1",
        "reading-layout 0 167 60.6",
        "notice-is 1 config problem. Line 5: Expected a whole outline level.",
        "menu 97",
    ])

    # 5. CFG-03: Isolated profile via XDG_CONFIG_HOME (without SIMPLEMD_BLOOD_HOME) keeps HOME untouched,
    #    and SIMPLEMD_BLOOD_HOME overrides XDG_CONFIG_HOME.
    xdg = root / "xdg"
    fake_home = root / "fake-home"
    (xdg / "simplemd-blood").mkdir(parents=True)
    fake_home.mkdir()
    (xdg / "simplemd-blood" / "config").write_text("paper-size = a4\n")
    env_xdg = dict(os.environ, HOME=str(fake_home), XDG_CONFIG_HOME=str(xdg),
                   SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu")
    env_xdg.pop("SIMPLEMD_BLOOD_HOME", None)
    pdf_a4 = root / "xdg-a4.pdf"
    subprocess.run([exe, "export", notes / "Alpha.md", "--format", "pdf", "-o", pdf_a4],
                   env=env_xdg, check=True, timeout=15)
    assert "595.28 x 841.89" in subprocess.check_output(["pdfinfo", pdf_a4], text=True)
    assert not (fake_home / ".config").exists()
    override = root / "override-home"
    override.mkdir()
    (override / "config").write_text("paper-size = letter\n")
    pdf_letter = root / "override-letter.pdf"
    subprocess.run([exe, "export", notes / "Alpha.md", "--format", "pdf", "-o", pdf_letter],
                   env=dict(env_xdg, SIMPLEMD_BLOOD_HOME=str(override)), check=True, timeout=15)
    assert "612 x 792" in subprocess.check_output(["pdfinfo", pdf_letter], text=True)
    assert not (fake_home / ".config").exists()

print("Headless CFG proof passed (CFG-03, CFG-10, CFG-17, CFG-20, CFG-53, CFG-118, CFG-133, CFG-139)")
