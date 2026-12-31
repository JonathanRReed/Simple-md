"""Exercise file commands, picker accessibility, tab history and outline keys."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

assert os.environ["MAC_SLOT_HELD"]
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root/"profile"
    home.mkdir()
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(root),
               SIMPLEMD_BLOOD_RESTORE="1")
    def play(commands):
        steps = root/"steps"
        steps.write_text(commands+"cmd q\nquit?\n")
        result = subprocess.run([sys.argv[1],"--window-drive",steps],env=env,
                                text=True,capture_output=True,timeout=20)
        if result.returncode:
            print(result.stderr)
            sys.exit(1)
        return result.stderr

    a,b,c,d = [root/name for name in ("Atlas.md","Brook.md","Creek.md","Dunes.md")]
    for note in (a,b,c,d):
        note.write_text("# "+note.stem+"\n\nAlong the water.\n")
    (home/"state").write_text("".join(f"recent = 0 0 {root}/old{i}.md\n" for i in range(15)))
    result = play(f"""recent-count 12
menu 6
recent-count 0
open {a}
cmd quick
choices Atlas.md
key 27 0
cmd B
choices Atlas.md|Brook.md|Creek.md|Dunes.md|profile
key 63233 0
tree
key 13 0
front-file Brook.md
tabs count 1
cmd [
front-file Atlas.md
cmd ]
front-file Brook.md
invoke 39
menu 181
front-file Creek.md
tabs count 2
open {d}
open {a}
cmd w
cmd w
cmd T
front-file Dunes.md
cmd T
front-file Atlas.md
tabs count 4
open {c}
tabs count 4
invoke 185
tabs count 2
menu-check 184 0 1 0 Close Other Tabs
tabs count 2
menu 35
type brk
choices Brook.md
key 13 1
front-file Creek.md
split 0 0
menu 92
open {a}
open {d}
cmd P
type Close Other Tabs
choices Close Other Tabs
key 13 0
tabs count 2
front-file Dunes.md
""")
    assert "AXRow 0 Brook.md" in result, result[-400:]
    play(f"""tabs count 2
front-file Dunes.md
cmd 1
front-file Brook.md
cmd w
tabs count 2
front-file Dunes.md
cmd 1
invoke 39
cmd w
tabs count 1
""")
    guide = root/"Ridge.md"
    shutil.copy("app/proof/first.md",guide)
    play(f"""open {guide}
cmd O
key 63275 0
cmd C
table-board #last-part
key 63273 0
key 63233 0
cmd C
table-board #section-1
type lstprt
cmd C
table-board #last-part
key 13 0
at finalword
""")
    if os.environ.get("ROUTE_PICTURES"):
        out = Path(os.environ["ROUTE_PICTURES"])
        out.mkdir(parents=True,exist_ok=True)
        shutil.copy("spikes/page/moon.png",root/"moon.png")
        guide.write_text("# Along the ridge\n\nA field notebook\n\n## Evening light\n\n![Moon](moon.png)\n\n## The return trail\n\nFollow the brook to the bridge.\n")
        for theme,tag in (("light",24),("dark",25)):
            play(f"""open {guide}
menu {tag}
pause
menu 37
shot {out}/sidebar-{theme}.png
key 27 0
menu 34
shot {out}/outline-{theme}.png
menu 34
menu 49
picture moon.png
shot {out}/viewer-{theme}.png
key 27 0
""")
