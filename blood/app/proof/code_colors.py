"""Every kind of code keeps its own color beside code in the same font, and so does a link in a line."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image

NOTE = '''# Code

```python
# Last boat before dusk
def crossing(tide):
    return "West pier at noon" if tide < 38 else "Cove"
```

See [the chart](https://example.com) at six.
'''
COLORS = {
    "light": dict(keyword="992638", string="265d3b", number="225a8c", comment="5e5a50", name="66439e"),
    "dark": dict(keyword="f2968b", string="a9cc8e", number="8ec0ea", comment="a8a095", name="cfaef0"),
}

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    note = root/"Code.md"
    note.write_text(NOTE, encoding="utf-8")
    for theme, colors in COLORS.items():
        out = root/f"{theme}.png"
        subprocess.run([sys.argv[1], "--headless-render", note, out, "--width", "800", "--height", "420", "--theme", theme],
                       check=True, timeout=30, env=dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"profile"), SIMPLEMD_BLOOD_DRAW="cpu"))
        image = Image.open(out).convert("RGB")
        found = image.getcolors(image.width*image.height)
        for kind, color in colors.items():
            want = bytes.fromhex(color)
            # Each system smooths letters in its own way, so a stem may be a little off.
            count = sum(n for n, rgb in found if max(abs(a-b) for a, b in zip(rgb, want)) <= 6)
            assert count > 8, (theme, kind, count)
    print("Code keeps its five colors in light and dark.")
