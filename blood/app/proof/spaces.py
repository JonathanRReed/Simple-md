"""Write (Live Preview): every typed space/tab/NBSP/RTL space moves the caret at once."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drive_cases import source

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
save_dir = Path(sys.argv[3]).resolve() if len(sys.argv) >= 4 and sys.argv[2] == "--save-pictures" else None


def env_for(root):
    profile = root / "profile"
    profile.mkdir(exist_ok=True)
    (profile / "config").write_text("autosave = false\nappearance = light\n")
    (profile / "state").write_text("window = 0 0 900 700\n")
    return dict(
        os.environ,
        SIMPLEMD_BLOOD_HOME=str(profile),
        SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
        SIMPLEMD_BLOOD_DRAW="cpu",
    )


def run_steps(root, raw, steps, timeout=30):
    note = root / "note.md"
    note.write_bytes(raw.encode("utf-8"))
    script = root / "steps"
    script.write_text("\n".join([f"open {note}", "reader-idle", "in-read", *steps]) + "\n", encoding="utf-8")
    p = subprocess.run([exe, "--headless-drive", script], env=env_for(root),
                       text=True, capture_output=True, timeout=timeout)
    assert p.returncode == 0, f"drive failed ({p.returncode}):\n{p.stderr[-1200:]}"
    return note, p.stderr


def caret_box(off_path, on_path):
    a = Image.open(off_path).convert("RGB")
    b = Image.open(on_path).convert("RGB")
    box = ImageChops.difference(a, b).getbbox()
    assert box is not None, f"caret not visible between {off_path.name} and {on_path.name}"
    return box


def assert_other_rows_unchanged(off0_path, off1_path, band_y0, band_y1, label):
    a = Image.open(off0_path).convert("RGB")
    b = Image.open(off1_path).convert("RGB")
    w, h = a.size
    top_end = max(0, band_y0 - 16)
    bot_start = min(h, band_y1 + 16)
    if top_end > 0:
        diff_top = ImageChops.difference(a.crop((0, 0, w, top_end)), b.crop((0, 0, w, top_end))).getbbox()
        assert diff_top is None, f"{label}: pixels above active row moved: {diff_top}"
    if bot_start < h:
        diff_bot = ImageChops.difference(a.crop((0, bot_start, w, h)), b.crop((0, bot_start, w, h))).getbbox()
        assert diff_bot is None, f"{label}: pixels below active row moved: {diff_bot}"


def shot_pair(root, tag):
    off = root / f"{tag}-off.png"
    on = root / f"{tag}-on.png"
    return off, on, ["caret-phase off", f"shot {off}", "caret-phase on", f"shot {on}"]


# 1. Trailing spaces at end of heading, paragraph, list, task, quote, table cell, last line,
#    plus multiple spaces between words, tabs, NBSP, and saved bytes + Read unchanged.
raw_doc = (
    "# Station log\n\n"
    "Notes for agents.\n\n"
    "- Keep it short.\n\n"
    "- [ ] Finish task.\n\n"
    "> A quote.\n\n"
    "| a | b |\n| - | - |\n| one | two |\n\n"
    "Hello world\n\n"
    "last line"
)

line_cases = [
    ("heading", raw_doc.index("\n")),
    ("para", raw_doc.index("agents.") + 7),
    ("list", raw_doc.index("short.") + 6),
    ("task", raw_doc.index("task.") + 5),
    ("quote", raw_doc.index("quote.") + 6),
    ("table", raw_doc.index("one") + 3),
    ("between", raw_doc.index("Hello ") + 6),
    ("last", len(raw_doc)),
]

for name, at in line_cases:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        read_before = root / "read-before.png"
        read_after = root / "read-after.png"
        steps = [f"shot {read_before}", "menu 59", "reader-idle", f"writing-select {at} {at}"]
        pairs = []
        off0, on0, s0 = shot_pair(root, "s0")
        pairs.append((off0, on0))
        steps += s0
        for i in range(1, 6):
            steps.append("key 32 0")
            offi, oni, si = shot_pair(root, f"s{i}")
            pairs.append((offi, oni))
            steps += si
        expected = raw_doc[:at] + "     " + raw_doc[at:]
        steps += [source(expected), "menu 52", "menu 187", "reader-idle", f"shot {read_after}"]
        note, _ = run_steps(root, raw_doc, steps)
        assert note.read_bytes() == expected.encode("utf-8"), (name, "saved bytes mismatch")

        boxes = [caret_box(off, on) for off, on in pairs]
        xs = [b[0] for b in boxes]
        for i in range(1, len(xs)):
            assert xs[i] > xs[i - 1], f"{name}: space {i} did not move caret: {xs}"
        assert_other_rows_unchanged(pairs[0][0], pairs[5][0], boxes[0][1], boxes[0][3], name)

        # In Read mode, trailing/collapsed spaces are still dropped so the rendered page matches.
        # The ring that shows the page has the keyboard runs along the window's edge.
        inside = (4, 4, 1796, 1396)
        rdiff = ImageChops.difference(
            Image.open(read_before).convert("RGB").crop(inside),
            Image.open(read_after).convert("RGB").crop(inside),
        ).getbbox()
        assert rdiff is None, f"{name}: Read view changed after trailing/collapsed spaces: {rdiff}"

        if save_dir is not None and name == "para":
            save_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(pairs[0][1], save_dir / "before-five-spaces.png")
            shutil.copyfile(pairs[5][1], save_dir / "after-five-spaces.png")

print("ok: 8 block/inline space cases")

# 2. Middle of paragraph before source line break: caret advances and does not cover following word.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    raw_mid = "Alpha\nBeta\n\nFooter line."
    at = 5
    steps = ["menu 59", "reader-idle", f"writing-select {at} {at}"]
    pairs = []
    for i in range(4):
        if i > 0:
            steps.append("key 32 0")
        offi, oni, si = shot_pair(root, f"m{i}")
        pairs.append((offi, oni))
        steps += si
    steps.append(source("Alpha   \nBeta\n\nFooter line."))
    run_steps(root, raw_mid, steps)
    boxes = [caret_box(off, on) for off, on in pairs]
    xs = [b[0] for b in boxes]
    assert xs[1] > xs[0] and xs[2] > xs[1] and xs[3] > xs[2], f"mid-para caret x: {xs}"
    # After 1 space (still soft break), caret must sit in whitespace, not over dark ink of Beta.
    off1 = Image.open(pairs[1][0]).convert("L")
    cbox = boxes[1]
    strip = off1.crop((cbox[0], cbox[1] + 2, cbox[2], cbox[3] - 2))
    assert strip.getextrema()[0] > 180, f"caret overlapped text ink after 1 space before newline: {strip.getextrema()}"

print("ok: mid-paragraph soft/hard break")

# 3. Empty note and blank line between paragraphs.
for label, raw_blank, at in [("empty", "", 0), ("blank-between", "First\n\n\nSecond", 7)]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        steps = ["menu 59", "reader-idle", f"writing-select {at} {at}"]
        pairs = []
        for i in range(4):
            if i > 0:
                steps.append("key 32 0")
            offi, oni, si = shot_pair(root, f"b{i}")
            pairs.append((offi, oni))
            steps += si
        steps.append(source(raw_blank[:at] + "   " + raw_blank[at:]))
        run_steps(root, raw_blank, steps)
        xs = [caret_box(off, on)[0] for off, on in pairs]
        assert xs[1] > xs[0] and xs[2] > xs[1] and xs[3] > xs[2], f"{label}: {xs}"

print("ok: empty note and blank line")

# 4. Tabs, NBSP, and RTL trailing spaces.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    raw_sp = "Notes\n\nSecond"
    steps = ["menu 59", "reader-idle", "writing-select 5 5"]
    off0, on0, s0 = shot_pair(root, "t0")
    off1, on1, s1 = shot_pair(root, "t1")
    off2, on2, s2 = shot_pair(root, "t2")
    steps += s0 + ["key 9 0"] + s1 + ["type \u00A0"] + s2 + [source("Notes\t\u00A0\n\nSecond")]
    run_steps(root, raw_sp, steps)
    x0, x1, x2 = caret_box(off0, on0)[0], caret_box(off1, on1)[0], caret_box(off2, on2)[0]
    assert x1 > x0 + 6 and x2 > x1, f"tab/nbsp caret x: {(x0, x1, x2)}"

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    raw_rtl = "مرحبا\n\nثاني"
    at = len("مرحبا".encode("utf-8"))
    steps = ["menu 59", "reader-idle", f"writing-select {at} {at}"]
    pairs = []
    for i in range(4):
        if i > 0:
            steps.append("key 32 0")
        offi, oni, si = shot_pair(root, f"r{i}")
        pairs.append((offi, oni))
        steps += si
    steps.append(source("مرحبا   \n\nثاني"))
    run_steps(root, raw_rtl, steps)
    boxes = [caret_box(off, on) for off, on in pairs]
    xs = [b[0] for b in boxes]
    assert xs[1] < xs[0] and xs[2] < xs[1] and xs[3] < xs[2], f"RTL trailing spaces did not move caret left: {xs}"
    assert_other_rows_unchanged(pairs[0][0], pairs[3][0], boxes[0][1], boxes[0][3], "rtl")

print("ok: tab, NBSP, RTL")

# 5. Column edge: many spaces pan inside column without moving other paragraphs.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    raw_edge = "Edge\n\nBelow line stays put."
    steps = ["menu 59", "reader-idle", "writing-select 4 4"]
    off0, on0, s0 = shot_pair(root, "e0")
    off1, on1, s1 = shot_pair(root, "e1")
    steps += s0 + ["key 32 0"] * 140 + s1 + [source("Edge" + " " * 140 + "\n\nBelow line stays put.")]
    run_steps(root, raw_edge, steps)
    b0 = caret_box(off0, on0)
    b1 = caret_box(off1, on1)
    img_w = Image.open(off1).size[0]
    assert b1[0] > b0[0] and b1[2] < img_w, f"edge caret out of bounds: {b0} -> {b1} (w={img_w})"
    assert_other_rows_unchanged(off0, off1, b0[1], b0[3], "edge")

print("ok: column edge")

# 6. Click, arrows, Home/End, selection, and backspace agree with shown spaces.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    raw_nav = "Notes for agents.\n\nSecond."
    at = len("Notes for agents.")
    # First pass: measure pixel coordinates of spaces 0..5.
    steps = ["menu 59", "reader-idle", f"writing-select {at} {at}"]
    pairs = []
    for i in range(6):
        if i > 0:
            steps.append("key 32 0")
        offi, oni, si = shot_pair(root, f"n{i}")
        pairs.append((offi, oni))
        steps += si
    run_steps(root, raw_nav, steps)
    boxes = [caret_box(off, on) for off, on in pairs]
    scale = Image.open(pairs[0][0]).size[0] / 900.0
    xs = [b[0] for b in boxes]
    cy = int(((boxes[0][1] + boxes[0][3]) * 0.5) / scale)
    click_x3 = int(xs[3] / scale)

    # The first pass left a draft, so the second gets a profile of its own.
    root = root / "second"
    root.mkdir()
    # Second pass: test Left, Home, End, Shift+Left selection paint, Click at space 3, Backspace.
    off_sel, on_sel, s_sel = shot_pair(root, "sel")
    off_end, on_end, s_end = shot_pair(root, "end")
    off_bs, on_bs, s_bs = shot_pair(root, "bs")
    steps2 = [
        "menu 59", "reader-idle",
        f"writing-select {at} {at}",
        "key 32 0", "key 32 0", "key 32 0", "key 32 0", "key 32 0",
        f"carets {at + 5},{at + 5}",
        "key 63234 0", f"carets {at + 4},{at + 4}",       # Left
        "key 63273 0", "carets 0,0",                        # Home
        "key 63275 0", f"carets {at + 5},{at + 5}",         # End
        *s_end,
        "key 63234 2", "key 63234 2", f"carets {at + 5},{at + 3}",  # Shift+Left x2
        *s_sel,
        f"to {click_x3} {cy}", "click", f"carets {at + 3},{at + 3}",  # Click on 3rd space
        "key 127 0", f"carets {at + 2},{at + 2}",           # Backspace
        *s_bs,
        source("Notes for agents.    \n\nSecond."),
    ]
    run_steps(root, raw_nav, steps2)
    end_box = caret_box(off_end, on_end)
    assert abs(end_box[0] - xs[5]) <= 2, f"End caret mismatch: {end_box[0]} vs {xs[5]}"
    bs_box = caret_box(off_bs, on_bs)
    assert abs(bs_box[0] - xs[2]) <= 2, f"Backspace caret mismatch: {bs_box[0]} vs {xs[2]}"
    # Selection highlight must paint in the trailing space band (between xs[3] and xs[5]).
    sel_diff = ImageChops.difference(
        Image.open(off_end).convert("RGB").crop((xs[3] - 2, boxes[0][1], xs[5] + 2, boxes[0][3])),
        Image.open(off_sel).convert("RGB").crop((xs[3] - 2, boxes[0][1], xs[5] + 2, boxes[0][3])),
    ).getbbox()
    assert sel_diff is not None, "Selection highlight missing on trailing spaces"

print("ok: click, arrows, Home/End, selection, backspace")
