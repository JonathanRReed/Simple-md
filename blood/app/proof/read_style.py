"""Measure the rows and rules sent to the reader and sample the painted syntax."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
text = "A\n\nB\n\n" + "".join("#"*level+f" Heading {level}\n\nBody\n\n" for level in range(1, 7))
text += "- Walk\n\n| A | B |\n|---|---|\n| 1 | 2 |\n| 3 | 4 |\n\n> Quote\n\n```js\nconst value = 42;\n```\n"


def close(actual, expected):
    # Each baseline and block origin is snapped separately.
    assert abs(actual-expected) <= 1.5, (actual, expected)


def check_frame(name, lines, boxes, shot):
    github = name=="github"
    em = 16 if github else 20
    sizes = [2, 1.5, 1.25, 1, .875, .85] if github else [2.05, 1.55, 1.25, 1.08, .83, .67]
    heights = [1.25]*6 if github else [1.15, 1.22, 1.3, 1.4, 1.68, 1.68]
    assert [int(row[0]) for row in lines] == [*range(15), *([15]*6), 16, 17], lines
    left = lines[0][1]

    def gap(i):
        return lines[i][2]-lines[i-1][2]-lines[i-1][3]

    close(gap(1), 16 if github else .9*em)
    for level, (size, height) in enumerate(zip(sizes, heights), 1):
        i = 2*level
        close(lines[i][3], em*size*height)
        close(gap(i), 24 if github else em*size*1.8)
        rule = github and level <= 2
        close(gap(i+1), 16+(em*size*.3+1 if rule else 0) if github else em*size*.55)
        rules = [y for x, y, w, h, _ in boxes if h==1 and w>500 and lines[i][2] < y < lines[i+1][2]]
        assert len(rules)==int(rule), (level, rules)

    close(lines[14][1]-left, (2 if github else 1.5)*em)
    pad_x, pad_y = (13, 6) if github else (12, 8)
    pitch = 1.5*em*(1 if github else .9)
    table = lines[15:21:2]
    for _, x, y, h in table:
        assert abs(x-left-pad_x) < .1
        close(h, pitch)
        assert any(abs(by-y-h-pad_y)<1 and bh==1 for _, by, _, bh, _ in boxes)
    for a, b in zip(table, table[1:]):
        close(b[2]-a[2], pitch+2*pad_y+1)
    if github:
        assert sum(w==1 and h>30 for _, _, w, h, _ in boxes)==9
        stripes = [y for _, y, w, h, _ in boxes if w>500 and h>30]
        assert len(stripes)==1
        close(stripes[0]+pad_y, table[2][2])

    with Image.open(shot) as image:
        scale = image.width/860
        _, x, y, h = lines[-1]
        code = image.crop((round(x*scale), round(y*scale), round((x+250)*scale), round((y+h)*scale)))
        colors = {color for _, color in code.convert("RGB").getcolors(65536)}
        expected = ["992638","225a8c"] if name=="light" else ["f2968b","8ec0ea"]
        for value in expected:
            assert tuple(bytes.fromhex(value)) in colors, (name, value)
        if github:
            for _, x, y, h in (lines[12], lines[-2]):
                muted = image.crop((round(x*scale), round(y*scale), round((x+200)*scale), round((y+h)*scale)))
                assert tuple(bytes.fromhex("b5ac9c")) in {color for _, color in muted.convert("RGB").getcolors(65536)}


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    (home/"config").write_text("appearance=light\nui-motion=off\nreading-font-size=20\n")
    (home/"state").write_text("window = 0 0 860 1800\n")
    note = root/"Reader.md"
    note.write_text(text)
    steps = root/"steps"
    steps.write_text(f"""open {note}
read-layout light
shot {root}/light.png
menu 25
read-layout dark
shot {root}/dark.png
menu 48
read-layout github
shot {root}/github.png
""")
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    run = subprocess.run([sys.argv[1], "--headless-drive", steps], env=env, capture_output=True,
                         text=True, timeout=20)
    assert run.returncode==0, run.stderr[-500:]
    frames = {}
    for line in run.stderr.splitlines():
        if line.startswith("frame "):
            _, name, reads = line.split()
            rows, boxes = [], []
            frames[name] = (int(reads), rows, boxes)
        elif line.startswith(("line ", "box ")):
            (rows if line.startswith("line ") else boxes).append(list(map(float,line.split()[1:])))
    assert frames["light"][0]==frames["dark"][0]>0, "palette change read the code again"
    for name in ("light", "dark", "github"):
        check_frame(name, *frames[name][1:], root/f"{name}.png")
    print("Reader heading gaps, rules, table cells, list indentation and syntax recoloring passed")
