"""Write starts where the page is being read, and a letter typed in Read goes there."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
from drive_cases import source

assert os.environ.get("MAC_SLOT_HELD")
exe = Path(sys.argv[1]).resolve()
LONG = "# Station log\n\n" + "".join(f"Line {i:03d} of the log.\n\n" for i in range(200))


def run(raw, steps, config="", mode=0o644):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        profile = root / "profile"
        profile.mkdir()
        (profile / "config").write_text("autosave = false\n" + config)
        (profile / "state").write_text("window = 0 0 900 700\n")
        note = root / "note.md"
        note.write_bytes(raw.encode())
        note.chmod(mode)
        script = root / "steps"
        script.write_text("\n".join([f"open {note}", "reader-idle", "in-read", *steps]) + "\n")
        p = subprocess.run([exe, "--headless-drive", script], text=True, capture_output=True, timeout=40,
                           env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root), SIMPLEMD_BLOOD_DRAW="cpu"))
        assert p.returncode == 0, (steps, p.stderr[-700:])
        return note.read_bytes().decode()


def good(raw, steps, **kw):
    assert run(raw, steps, **kw) == raw


# 1. The caret stands in the line being read, in sight, and the page stays where it is.
def written_line(steps):
    saved = run(LONG, [*steps, "menu 59", "reader-idle", "type §", "menu 52", "reader-idle"])
    assert saved.replace("§", "") == LONG and saved.count("§") == 1, steps
    row = next(line for line in saved.split("\n") if "§" in line)
    assert row.startswith("Line ") and row.endswith(" of the log.§"), row
    return int(row[5:8])


third = 262
lines = []
for down in (0, 2000, 4000):
    at = [f"scroll -{down}"] if down else []
    lines.append(written_line(at))
    # The line under a third of the page, by the page's own hit test.
    assert abs(lines[-1] - written_line([*at, f"to 400 {third}", "click"])) <= 1, (down, lines)
assert lines[0] < 15 and lines[1] - lines[0] > 20 and lines[2] - lines[1] > 20, lines
# A click in Read that is still in sight wins; one that was scrolled away doesn't.
low = written_line(["scroll -2000", "to 400 600", "click"])
assert lines[1] < low < lines[1] + 20, (lines, low)
assert written_line(["to 400 300", "click", "scroll -2000"]) == lines[1]
with tempfile.TemporaryDirectory() as tmp:
    a, b = Path(tmp).resolve() / "read.png", Path(tmp).resolve() / "write.png"
    good(LONG, ["scroll -2000", f"shot {a}", "menu 59", "reader-idle", "caret-phase off", f"shot {b}"])
    read, write = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    k = read.size[0] / 900
    part = (int(100 * k), int(90 * k), int(800 * k), int(190 * k))
    assert len(set(read.crop(part).getdata())) > 20 and ImageChops.difference(read.crop(part), write.crop(part)).getbbox() is None, "the page moved"
print("ok: Write starts in the line being read")

# 2. Write, Read, Write: the caret is where it was.
at = LONG.index("Line 005") + 4
good(LONG, ["menu 59", "reader-idle", f"writing-select {at} {at}", "menu 187", "reader-idle", "menu 59", "reader-idle", f"carets {at},{at}"])
print("ok: the caret comes back")

# 3. An empty note.
good("", ["menu 59", "reader-idle", "carets 0,0", "type a", source("a")])

# 4. Letters typed in Read arrive once, in order, in one place.
short = "# Title\n\nHello\n"
good(short, ["to 400 400", "type abc", "reader-idle", source("# Title\n\nHelloabc\n"), "menu 54", "reader-idle", source(short)])
good(short, ["type É", "type x", "reader-idle", source("# Title\n\nHelloÉx\n")])
# What was selected for reading stays; the letter goes behind it.
good(short, ["menu 13", "type z", "reader-idle", source("# Title\n\nHelloz\n")])
print("ok: letters typed in Read")

# 5. Keys that read keep reading, and a locked or protected note stays as it is.
good(LONG, ["key 32 0", "key 63233 0", "reader-idle", "in-read"])
good(short, ["menu 44", "type q", "reader-idle", "in-read"])
good(short, ["type q", "reader-idle", "in-read"], mode=0o444)
good(short, ["type q", "reader-idle", "in-read"], config="vim = true\n")
# Vim starts on a letter of the line, where its commands work.
good("# Title\n\n41\n", ["menu 59", "reader-idle", "vim-mode NORMAL", "key 97 8", source("# Title\n\n42\n"), "type u", source("# Title\n\n41\n")], config="vim = true\n")
good(short, ["menu 14", "type He", "reader-idle", "in-read"])
print("ok: reading keys, locked and protected notes, Vim, Find")
