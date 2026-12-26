"""Run with mac-slot, passing the release executable. Old reader left, Blood right."""
import os
from pathlib import Path
import subprocess
import sys

assert os.environ.get("MAC_SLOT_HELD")
root = Path(__file__).resolve().parents[2]
spike = root/"spikes/page"
out = root/"build/comparison"
out.mkdir(exist_ok=True, parents=True)
exe = Path(sys.argv[1]).resolve()
cases = {
    "prose": (spike/"sample.md").read_text(),
    "math": (root/"pkg/page/proof/pages/math.md").read_text(),
    "charts": (root/"pkg/page/proof/pages/charts.md").read_text(),
    "guide": (root/"app/proof/first.md").read_text(),
    "alerts": "# Field notes\n\n" + "\n\n".join(f"> [!{tag}]\n> {s}" for tag,s in zip(
        ["NOTE","TIP","IMPORTANT","WARNING","CAUTION"],
        ["The tide is coming in.","Check the rope first.","Sign the logbook.","The last step is loose.","The gate closes at six."])),
    "table": "# Inventory\n\n| Part | Code | Count |\n|:--|:--:|--:|\n" + "| *Pen* | `ink` | 2 |\n| **Paper** | A4 | 500 |\n"*6,
    "code": """# Two ways to count

```python
def count(notes):
    return sum(1 for line in notes if line.strip())
```

```typescript
const total = (xs: number[]) =>
  xs.reduce((a, b) => a + b, 0);
```
""",
    "lists": """# Packing list

1. Cabin
   - [x] Blankets
   - [ ] Reading light
2. Boat
   - Oars
   - Anchor

> The last boat leaves at dusk.

---

- Apples
- Pears
- Plums
""",
    "details": """# Trip log

<details open>
<summary>Departure</summary>

We left at **eight**.

</details>

<details>
<summary>Return</summary>

Hidden text

</details>

<script>alert(1)</script>

Next stop.
""",
    "notes": """# The crossing

A note about the boat.[^boat] Another about the crew.[^crew]

## Crew

A second mention.[^boat]

[^boat]: Two oars and a spare.
[^crew]: There were four of us.
""",
    "unicode": "# Café au lait\n\nSnow 雪, water 水, moon 月. **Crème brûlée** and tea.\n\nΔοκιμή · Ελληνικά · 日本語 · 한글\n\n🌙 ⚓️ 🧭\n\n" + "漢字かな交じり文は、語の間に空白がない。"*8,
    "metadata": "---\ntitle: A winter walk\nauthor: Jo\ntags: [travel, snow]\n---\n\n# A winter walk\n\nThe snow fell all night.\n\n## Route\n\nOver the hill and back.",
}
for name,content in cases.items():
    if len(sys.argv)>2 and name not in sys.argv[2:]: continue
    case = out/name
    case.mkdir(exist_ok=True)
    src = case/"page.md"
    src.write_text(content)
    for asset in ("wave.svg","moon.png"):
        (case/asset).write_bytes((spike/asset).read_bytes())
    print(name,flush=True)
    with (case/"reference.log").open("w") as log:
        subprocess.run(["bun",spike/"reference.ts"],env=dict(os.environ, READER_OUT=str(case), READER_FILE=str(src)),stdout=log,stderr=log,check=True,timeout=35)
    for theme in ["light","dark"]:
        new = case/f"new-{theme}.png"
        subprocess.run([exe,"--headless-render",src,new,"--width","760","--height","760","--theme",theme],check=True,timeout=10)
        subprocess.run(["magick",case/f"old-{theme}.png",new,"+append","-resize","1040x","-strip",out/f"{name}-{theme}.png"],check=True)
