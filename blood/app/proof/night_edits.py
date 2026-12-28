"""Seeded differential sessions. Run under mac-slot with the headless executable."""
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import tempfile

MODES = (51, 59, 84)
WORDS = ("猫", "👩🏽‍💻", "e\u0301", "אבג", "العربية", "☃", "é", "x", "\t", "a\nb", "😶‍🌫️", "👨‍👩‍👧‍👦")


def pasted(document, item):
    # EDITOR.md specifies the dominant ending at open for paste, with LF for ties.
    endings = re.findall(r"\r\n|\n|\r", document)
    counts = {end: endings.count(end) for end in ("\r\n", "\n", "\r")}
    best = [end for end, count in counts.items() if count == max(counts.values())]
    ending = best[0] if len(best)==1 else "\n"
    return re.sub(r"\r\n|\n|\r", lambda _: ending, item.replace("\0", ""))


def exact(value):
    return "source-bytes " + value.translate(str.maketrans(" \n\r", "␠␊␍"))


def select(value, a, b):
    return f"writing-select {len(value[:a].encode())} {len(value[:b].encode())}"


def play(exe, body, steps, suffix="md", config="", timeout=90, image=False):
    assert os.environ["MAC_SLOT_HELD"]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve() / "session-proof"
        root.mkdir()
        profile = root / "profile"
        profile.mkdir()
        (profile / "config").write_text("autosave = false\n" + config)
        note = root / ("Night." + suffix)
        note.write_bytes(body.encode())
        if image:
            fixture = Path(__file__).resolve().parents[2] / "spikes/page/moon.png"
            (root/"moon.png").write_bytes(fixture.read_bytes())
        script = root / "steps"
        copies = [step[1].encode() for step in steps if isinstance(step, tuple)]
        steps = ["say" if isinstance(step, tuple) else step for step in steps]
        script.write_text("\n".join([f"open {note}", *steps]))
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(profile), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
                   SIMPLEMD_BLOOD_DRAW="cpu")
        run = subprocess.run([exe, "--headless-drive", script], capture_output=True, env=env, timeout=timeout)
        assert note.read_bytes() == body.encode()
        if run.returncode:
            raise AssertionError((run.returncode, run.stderr.decode(errors="replace")[-900:]))
        if copies:
            actual = re.findall(rb" copied \[(.*?)\] hover \[", run.stderr, re.S)
            assert actual == copies, [(a,b) for a,b in zip(actual,copies) if a != b][:2]


def session(mode, rounds):
    rng = random.Random(34210 + mode)
    raw = "# Note\r\n\r\n日本\t👩🏽‍💻 e\u0301\rשבת\nEnd"
    steps = [f"menu {mode}"]
    history = [raw]
    for i in range(rounds):
        if i % 17 == 16:
            mode = rng.choice([x for x in MODES if x != mode])
            steps.extend([f"menu {mode}", exact(history[-1])])
        if len(history) > 2 and rng.randrange(5) == 0:
            last = history.pop()
            steps.extend(["menu 54", exact(history[-1])])
            if rng.randrange(2):
                history.append(last)
                steps.extend(["menu 55", exact(last)])
        old = history[-1]
        # Work at Unicode scalar boundaries, never inside CRLF. Keep the last
        # letter as a sentinel since the driver trims trailing tabs.
        points = [j for j in range(len(old)) if old[j-1:j+1] != "\r\n"]
        a = rng.choice(points)
        b = rng.choice([j for j in points if a <= j <= a+5])
        item = rng.choice(WORDS)
        if old[a:b] == pasted(raw, item):
            item += "z"
        steps.append(select(old, a, b) if rng.randrange(2) else select(old, b, a))
        if "\n" in item or "\t" in item or rng.randrange(2):
            steps.extend(["private-paste " + item.replace("\t", "␉").replace("\n", "␊"), "menu 162"])
        else:
            steps.append("client-insert " + item)
        history.append(old[:a] + pasted(raw, item) + old[b:])
        steps.append(exact(history[-1]))
    for previous in reversed(history[:-1]):
        steps.extend(["menu 54", exact(previous)])
    return raw, steps


def bulk(mode, raw):
    middle = len(raw)//2
    new = raw[:middle] + "🐈" + raw[middle+1:]
    return raw, [f"menu {mode}", select(raw, middle, middle+1), "type 🐈", exact(new),
                 "menu 54", exact(raw), "menu 55", exact(new), "menu 54", exact(raw)]


def commands(mode):
    raw = "Intro 猫\r\n\r\n- [ ] North\r\n- [x] South\r\n\r\n| A | B |\r\n| --- | --- |\r\n| one | two |\r\n\r\nEnd"
    steps = [f"menu {mode}"]
    def try_edit(target, keys, want):
        a = raw.index(target)
        steps.extend([select(raw, a, a+len(target)), *keys, exact(want),
                      "menu 54", exact(raw), "menu 55", exact(want), "menu 54", exact(raw)])
    for tag, mark in [(62, "**"), (63, "*"), (144, "~~"), (145, "`")]:
        try_edit("Intro", [f"menu {tag}"], raw.replace("Intro", mark+"Intro"+mark))
    try_edit("North", ["menu 67"], raw.replace("[ ]", "[x]"))
    try_edit("South", ["key 63235 0", "key 13 0"], raw.replace("South", "South\r\n- [ ] "))
    try_edit("one", ["key 63234 0", "key 9 0", "type Z"], raw.replace("two", "Ztwo"))
    try_edit("Intro", ["private-paste 猫␀Z␉é␊א", "menu 162"], raw.replace("Intro","猫Z\té\r\nא"))
    steps.extend(["menu 167", "writing-select 0 0", "type dw", exact(raw[6:]),
                  "type u", exact(raw), "menu 167"])
    return raw, steps


def copies(mode):
    raw = "猫é 👩🏽‍💻\r\nעברית\tArabic العربية\nno final newline"
    steps = [f"menu {mode}"]
    rng = random.Random(8727+mode)
    for _ in range(40):
        a, b = sorted(rng.sample([i for i in range(len(raw)+1) if raw[i-1:i+1] != "\r\n"], 2))
        # Check raw clipboard bytes separately from paste normalization.
        steps += [select(raw, b, a), "menu 10", ("copy",raw[a:b]), "writing-select 0 0", "menu 162",
                  exact(pasted(raw,raw[a:b])+raw), "menu 54", exact(raw)]
    return raw, steps


def many(mode):
    rng = random.Random(991+mode)
    raw = "\r\n".join(f"{i} alpha!" for i in range(19))
    steps = [f"menu {mode}", "writing-select 2 7", "menu 164"]
    for _ in range(35):
        fields = rng.choices([s for s in WORDS if "\n" not in s and "\t" not in s], k=19)
        new = "\r\n".join(f"{i} {word}!" for i,word in enumerate(fields))
        steps += ["private-paste "+"␊".join(fields), "menu 162", exact(new),
                  "menu 54", exact(raw), "menu 55", exact(new), "menu 54", exact(raw)]
    return raw, steps


def marked(mode):
    # Requires the temporary driver built by night_mutations.py.
    raw = "🧭a猫b"
    return raw, [f"menu {mode}", "writing-select 5 8", "night-mark に", exact(raw),
                 "night-mark にほん", exact(raw), "night-cancel", exact(raw), "carets 5,8",
                 "night-mark に", "night-mark にほん", "night-commit 日本", exact("🧭a日本b"),
                 "menu 54", exact(raw), "menu 55", exact("🧭a日本b"), "menu 54", exact(raw)]


if __name__ == "__main__":
    for first in MODES:
        for test in [commands, copies] + ([many] if first != 59 else []):
            print(test.__name__, first, flush=True)
            play(sys.argv[1], *test(first))
        if len(sys.argv)>2:
            play(sys.argv[2], *marked(first))
        print("session", first, flush=True)
        play(sys.argv[1], *session(first, 300), timeout=180)
        for value in ("a"*100000, ("line " + "a"*993 + "\r\n")*5000):
            print("bytes", len(value), flush=True)
            play(sys.argv[1], *bulk(first, value))
