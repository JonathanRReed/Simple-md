"""keys.py APP OUT: presses every key that moves the cursor in the real Mac window, then types a letter and reads the file:
the letter has to be where the cursor belongs. GitHub's Macs only. Ends with 1 if one key is wrong."""
import json
import os
from pathlib import Path
import re
import subprocess as sp
import sys
import time

assert os.environ.get("GITHUB_ACTIONS") == "true" and sys.platform == "darwin"
APP, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
NOTES = Path.home()/"Key notes"
NOTES.mkdir(exist_ok=True)
CODE = dict(Left=123, Right=124, Down=125, Up=126, Home=115, End=119, PageUp=116, PageDown=121, q=12, a=0, s=1, z=6, w=13, one=18, three=20)
CMD, SHIFT, OPT = 1, 2, 4
VIEWS = dict(writing="one", source="three")


def hand(*pressed):
    sp.run([os.environ["HAND"], "key", *[f"{CODE[k]},{m}" for k, m in pressed]], check=True, timeout=60)


def picture(name):
    sp.run(["screencapture", "-x", "-C", str(OUT/f"{name}.png")], check=False, timeout=20)


def saved(path, until):
    """The file after Save, as soon as it is what we wait for."""
    end = time.monotonic()+6
    while True:
        text = path.read_text()
        if until(text) or time.monotonic() > end:
            return text
        time.sleep(.05)


class Note:
    def __init__(self, name, text, way):
        self.path, self.text, self.way = NOTES/f"{name}.md", text, way
        self.path.write_text(text)

    def place(self):
        hand(("a", CMD), ("Left", 0), *self.way)

    def typed(self, *pressed):
        """The file after going to the start place, the keys and the letter q. Undone again afterwards."""
        self.place()
        if pressed:
            hand(*pressed)
            time.sleep(.15)
        hand(("q", 0), ("s", CMD))
        after = saved(self.path, lambda t: "q" in t)
        for _ in range(4):
            hand(("z", CMD), ("s", CMD))
            back = saved(self.path, lambda t: t == self.text)
            if back == self.text:
                return after
            print("not back yet:", len(self.text), len(after), len(back), repr(back[:160]), flush=True)
            picture(f"not-back-{time.monotonic():.0f}")
        raise RuntimeError("the note could not be put back")


def expected(text, at, key, mods):
    """Every result that is right, as whole files."""
    lines = text.split("\n")
    row = text.count("\n", 0, at)
    start = text.rfind("\n", 0, at)+1
    stop = text.find("\n", at)
    stop = len(text) if stop < 0 else stop
    column = at-start
    if mods & OPT and key in ("Up", "Down"):
        # Option and an arrow moves the line, with Shift it copies the line, as the menu says.
        line, out = lines[row], lines[:]
        marked = line[:column]+"q"+line[column:]
        if mods & SHIFT:
            out[row:row+1] = [marked, line] if key == "Up" else [line, marked]
        else:
            other = row-1 if key == "Up" else row+1
            out[row], out[other] = out[other], marked
        return ["\n".join(out)]
    if mods & CMD or key in ("Home", "End"):
        target = [{"Left": start, "Home": start, "Right": stop, "End": stop, "Up": 0, "Down": len(text)}[key]]
    elif mods & OPT:
        target = [max([m.start() for m in re.finditer(r"\w+", text[start:at])], default=0)+start] if key == "Left" else \
            [at+re.match(r"\W*\w*", text[at:stop]).end()]
    else:
        # A page up or down: another line in that direction, the same column as far as the line goes.
        target, place = [], 0
        for i, line in enumerate(lines):
            if (i < row if key == "PageUp" else i > row) and abs(i-row) < 200:
                target.append(place+min(column, len(line)))
            place += len(line)+1
    if mods & SHIFT:
        return [text[:min(at, t)]+"q"+text[max(at, t):] for t in target]
    return [text[:t]+"q"+text[t:] for t in target]


paragraph = ["Amber boats carry seven lanterns.", "Every harbour has a bell.", "Brown ropes hold the mast.", "The tide turns at noon."]
short = "# Harbour\n\n"+"\n\n".join(paragraph*3)
big, n = ["# Harbour log"], 0
while n < 5_000_000:
    line = f"Day {len(big)}: {paragraph[len(big)%4]}"
    big.append(line)
    n += len(line)+2
big = "\n\n".join(big)
assert "q" not in short+big
# In the long note eight pages down, then into a word.
notes = [Note("Short", short, [("Down", 0)]*6+[("Right", 0)]*8), Note("Long", big, [("PageDown", 0)]*8+[("Right", 0)]*2)]
results = []
for note in notes:
    sp.Popen(["open", "-a", str(APP), str(note.path)])
    time.sleep(7)
    for view, number in VIEWS.items():
        hand((number, CMD | OPT))
        time.sleep(1.5)
        picture(f"{note.path.stem}-{view}-opened")
        note.place()
        hand(("q", 0))
        time.sleep(.5)
        picture(f"{note.path.stem}-{view}-letter")
        hand(("z", CMD))
        time.sleep(.3)
        begin = note.typed().index("q")
        row = note.text.count("\n", 0, begin)
        print(f"== {note.path.stem}, {view} view, starts in line {row+1}: {note.text.split(chr(10))[row]!r} at {begin}", flush=True)
        picture(f"{note.path.stem}-{view}")
        if begin == 0 or not note.text.split("\n")[row]:
            raise RuntimeError("the start place is no use")
        for key, mods in [(k, m) for m in (CMD, OPT) for k in ("Left", "Right", "Up", "Down")]+[(k, 0) for k in ("PageUp", "PageDown", "Home", "End")]:
            for shift in (0, SHIFT):
                name = "+".join([w for w, m in (("Command", CMD), ("Option", OPT), ("Shift", SHIFT)) if (mods | shift) & m]+[key])
                got = note.typed((key, mods | shift))
                right = got in expected(note.text, begin, key, mods | shift)
                at = got.find("q")
                results.append(dict(note=note.path.stem, view=view, key=name, ok=right, start=begin, letter=at, removed=len(note.text)+1-len(got)))
                print("ok   " if right else "WRONG", name, "" if right else results[-1], flush=True)
                if not right:
                    picture(f"{note.path.stem}-{view}-{name}")
    hand(("w", CMD))
    time.sleep(1)
(OUT/"keys.json").write_text(json.dumps(results, indent=1))
wrong = [r for r in results if not r["ok"]]
print(len(results), "keys,", len(wrong), "wrong")
sys.exit(1 if wrong else 0)
