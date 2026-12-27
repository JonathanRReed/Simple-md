"""Run through tools/proofs with LOOK set. Use the same steps on both revisions."""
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
for mode in ("light", "dark"):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve()
        root = base/"Field notes"
        root.mkdir()
        (root/"Maps").mkdir()
        home = base/"profile"
        home.mkdir()
        (home/"config").write_text(f"appearance = {mode}\n")
        files = [root/(name+".md") for name in ["Lake trail","Birds","Ferry schedule","Maps/Lake trail","Packing list"]]
        for f in files:
            f.write_text(sample)
        (home/"state").write_text("".join(f"recent = 0 0 {f}\nopened = {int(time.time())-age}\n" for f,age in zip(files,[120,7200,90000,270000])))
        def name(view):
            return out/f"{view}-{mode}.png"
        def shot(view):
            return f"shot {name(view)}.page.png\nframe-picture {name(view)}\n"
        steps = f"appearance {mode}\n"+shot("start")+f"open {files[0]}\nmenu 37\n"+shot("files")
        steps += "menu 34\nmenu 59\n"+shot("live")+"menu 51\n"+shot("source")
        steps += "resize {1200, 820}\nmenu 84\n"+shot("side")+"menu 50\nresize {900, 820}\n"
        steps += "menu 36\n"+shot("palette")+"key 27 0\n"
        steps += f"cmd ,\nsettings-picture {name('settings')}\n"
        (base/"steps").write_text(steps)
        env = dict(os.environ,SIMPLEMD_BLOOD_HOME=str(home), SIMPLEMD_BLOOD_EDIT_ONLY=str(base))
        result = subprocess.run([sys.argv[1],"--window-drive",base/"steps"],env=env,capture_output=True,text=True,timeout=28)
        (out/"drive.log").write_text(result.stderr)
        assert not result.returncode, result.stderr
        (base/"settings").mkdir()
        (base/"settings/config").write_text(f"appearance = {mode}\nautosave = false\n")
        (base/"note.md").write_text(" ferry leaves at nine.")
        (base/"other.md").write_text("Crossings")
        (base/"steps").write_text(f"""appearance {mode}
open {base}/note.md
menu 51
commit The
open {base}/other.md
state
pause
pause
open {base}/note.md
menu 4
state
menu 52
editor-value The ferry leaves at nine.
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
                        (base/"note.md").write_text("The ferry leaves at noon.")
                        break
                log="".join(lines)+proc.communicate(timeout=10)[0]
                assert proc.returncode==0 and "compare Difference" in log, log
            finally:
                if proc.poll() is None: proc.kill()
        assert conflict.is_file() and (base/"note.md").read_text()=="The ferry leaves at noon."
        name("conflict").write_bytes(conflict.read_bytes())
