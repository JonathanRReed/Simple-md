"""Run with LOOK=folder tools/proofs APP look.py. Inactive windows only."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


assert os.environ["MAC_SLOT_HELD"]
out = Path(os.environ["LOOK"]).resolve()
out.mkdir(exist_ok=True, parents=True)
sample = """# A walk beside the lake

The footpath starts at **North Pier**. Follow the water past the old ferry house, then take the narrow bridge into the woods.

## Before leaving

- [x] Check the ferry schedule
- [ ] Pack a lunch and a field guide

## Crossing times

| Stop | Outbound | Return |
| :--- | ---: | ---: |
| North Pier | 9:15 | 16:30 |
| Birch Bay | 9:45 | 16:00 |

> [!NOTE]
> The last ferry leaves an hour earlier on Sundays.

```swift
let distance = 12.5
```
"""
for mode in os.getenv("LOOK_MODES","light dark").split():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        root = base/"Field notes"
        root.mkdir()
        home = base/"profile"
        home.mkdir()
        (home/"config").write_text(f"appearance = {mode}\n")
        files = [root/(name+".md") for name in ["Lake trail","Birds","Ferry schedule","Map","冬の旅と湖の観察記録","Donaudampfschifffahrtsgesellschaft"]+[f"Trip {i}" for i in range(9)]]
        for f in files:
            f.write_text(sample)
        (home/"state").write_text("".join(f"recent = 0 0 {f}\nopened = {int(time.time())-age}\n" for f,age in zip(files,[120,7200,90000,270000])))
        def name(view):
            return out/f"{view}-{mode}.png"
        def shot(view):
            return f"shot {name(view)}.page.png\nframe-picture {name(view)}\n"
        steps = f"appearance {mode}\n"+shot("start")+f"open {files[0]}\n"+shot("one")
        for tag, view, close in [(186,"info","key 27 0"),(37,"files","menu 37"),(34,"outline","menu 34"),(36,"palette","key 27 0"),(14,"find","key 27 0"),(59,"live","menu 50"),(51,"source","menu 50"),(84,"side","menu 50")]:
            steps += f"menu {tag}\n"+("type ferry\n" if tag==14 else "")+shot(view)+close+"\n"
        steps += "".join(f"open {f}\n" for f in files[1:4])+shot("tabs")
        steps += "resize {600, 660}\n"+shot("narrow")
        steps += "".join(f"open {f}\n" for f in files[6:]+files[4:6])+shot("many")+"resize {1600, 840}\n"+shot("wide")
        empty = root/"Empty.md"
        empty.touch()
        large = root/"Journal.md"
        large.write_bytes((sample.encode()*30000)[:10*1024*1024])
        mdx = root/"Notes.mdx"
        mdx.write_text((sample+"\n<Card title=\"Trip\">Read the map</Card>\n\n")*12)
        for path,view in [(empty,"empty"),(large,"large"),(mdx,"mdx")]:
            steps += f"open {path}\nresize {{900, 820}}\n"+shot(view)
        steps += f"cmd ,\nsettings-picture {name('settings')}\n"
        (base/"steps").write_text(steps)
        env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(base))
        subprocess.run([sys.argv[1],"--window-drive",base/"steps"],env=env,check=True,timeout=28)
        (base/"settings").mkdir()
        (base/"settings/config").write_text(f"appearance = {mode}\nautosave = false\n")
        (base/"note.md").write_text("base")
        (base/"other.md").write_text("Crossings")
        (base/"steps").write_text(f"""appearance {mode}
open {base}/note.md
menu 51
commit edited
open {base}/other.md
state
pause
pause
open {base}/note.md
menu 4
state
menu 52
editor-value editedbase
menu 83
panel {base}/both.md
menu 53
cmd q
quit?
""")
        conflict = base/"conflict.png"
        env.update(SIMPLEMD_BLOOD_HOME=str(base/"settings"),SMD_COMPARE_PICTURE=str(conflict))
        with subprocess.Popen([sys.argv[1],"--window-drive",base/"steps"],env=env,text=True,
                              stderr=subprocess.STDOUT,stdout=subprocess.PIPE) as proc:
            try:
                lines=[]
                for line in proc.stdout:
                    lines.append(line)
                    if line.startswith("windows "):
                        (base/"note.md").write_text("incoming")
                        break
                log="".join(lines)+proc.communicate(timeout=10)[0]
                assert proc.returncode==0 and "compare Difference" in log, log
            finally:
                if proc.poll() is None: proc.kill()
        assert conflict.is_file() and (base/"note.md").read_text()=="incoming"
        name("conflict").write_bytes(conflict.read_bytes())
