"""Check the pixels of the code itself in Source, excluding the fence and its label."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from PIL import Image

assert os.environ["MAC_SLOT_HELD"]
# Reuse the page test's inputs, but check the editor after real menu commands.
fixtures = Path(__file__).resolve().parents[2]/"pkg/page/fence_languages_tests.blood"
table = fixtures.read_text().split("for (names,line) in [", 1)[1].split("] {", 1)[0]
cases = []
for names, sample in re.findall(r'^ *\("([^"]+)","(.*)"\),?$', table, re.M):
    code = json.loads('"'+sample+'"').replace("$$", "$")
    cases.extend((alias, code) for alias in names.split())
assert len(cases) == 130
cases.append(('js title="schedule.js"', "const x = 42"))

# Editorial keyword, string, number, comment, name, parameter and link.
inks = {
    "light": "992638 265d3b 225a8c 5e5a50 66439e 874717 26557d",
    "dark": "f2968b a9cc8e 8ec0ea a8a095 cfaef0 e5be82 82b4da",
}
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_DRAW="cpu")
    steps = root/"steps"
    failures = []
    batches = [(f"Languages-{i}.md", cases[i:i+16]) for i in range(0, len(cases), 16)]
    for name in ("COMMIT_EDITMSG", "MERGE_MSG", "SQUASH_MSG", "TAG_EDITMSG", "NOTES_EDITMSG"):
        batches.append((name, [("js", "const x = 42")]))
    for name, batch in batches:
        note = root/name
        body = "Start\n\n"+"".join(f"```{alias}\n{sample}\n```\n" for alias, sample in batch)
        note.write_text(body)
        (home/"config").write_text("writing-font-size=20\nwriting-line-height=1.5\nappearance=light\n"
                                  "source-line-numbers=false\nui-motion=off\n")
        (home/"state").write_text("window = 0 0 540 1450\n")
        steps.write_text(f"open {note}\nmenu 51\nshot {root}/{name}-light.png\nmenu 25\nshot {root}/{name}-dark.png\n")
        subprocess.run([sys.argv[1], "--headless-drive", steps], env=env, timeout=20, check=True)
        assert note.read_text() == body
        for mode, palette in inks.items():
            with Image.open(root/f"{name}-{mode}.png") as image:
                view = image.convert("RGB")
            scale = view.width/540
            assert view.height == 1450*scale
            for index, (alias, sample) in enumerate(batch):
                # The first prose line fixes the initial scroll position at the top.
                y = 32+(3+index*3)*25.5
                row = view.crop((0, round((y+1)*scale), view.width, round((y+24)*scale)))
                pixels = {color for count, color in row.getcolors(65536) if count >= 2}
                colors = {i for i, rgb in enumerate(palette.split()) if tuple(bytes.fromhex(rgb)) in pixels}
                if not name.endswith(".md"):
                    ink = "1d1b18" if mode=="light" else "ede7dc"
                    assert not colors and tuple(bytes.fromhex(ink)) in pixels, (mode, name, colors)
                    continue
                keyword_number = sample in ("const x = 42", "return 42", "SELECT 42", "return True")
                if not colors or (keyword_number and not {0, 2} <= colors):
                    failures.append((mode, alias, colors))
    assert not failures, failures
    print(len(cases), "Source fences and five plain Git messages in light and dark passed")
