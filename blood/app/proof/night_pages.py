"""Render 40 generated cases and group the originals for inspection."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image, ImageDraw

cases = [
    "# Wind and weather\n\n## Morning\n\nAt **first light**, head east.\n\n> Walk beside the wall.\n>\n> Cross at the bridge.\n\n---\n\nLast stop.",
    "# Packing list\n\n- [x] Coat and boots\n- [ ] Lunch for tomorrow\n  - Bread\n  - Pears\n\n10. Rope\n11. Compass\n\nBring a map.",
    "# Depths\n\n| Port | Low | High |\n| --- | ---: | ---: |\n| New Haven | 3.4 m | 4.5 m |\n| Bath | 2 m | 3 m |\n\nA reading at noon.",
    "### Source\n\n```python\nfor city in cities:\n    print(city.name, city.population, city.time_zone)\n```\n\nInline `city.name` and **more**.\n\n```unknown\nnever closed",
    "# 日本語と猫\n\n👨‍👩‍👧‍👦 é Naïve 👩🏽‍💻.\n\nשלום עולם\n\nصباح الخير 123\n\n中文 **强调**。\n\n[Go up](#top)",
    "---\ntitle: Evening\nplace: North Shore\n---\n\n# Stars\n\n> [!WARNING]\n> Lights out by ten.\n\nThe fish are biting.[^1]\n\n[^1]: Ask at the dock.",
    "# Notes\n\nBefore <Badge>**Blue**</Badge> after.\n\n<Card title={\n\n## Never closed\n\nTail text",
    "# Fragments\n\n**Incomplete _label [link](\n\n> > Nested quote\n\n$$\n\\frac{x+1}{2} = y\n$$\n\nBroken $math and `code.",
    "# Current track\n\n### Slope\n\n- Steady\n- Fast\n\n> A line that should wrap across several rows when the preview is small.\n\nBack home.",
    "# VeryLongHeadingWithoutAnySpacesOrPunctuationInTheMiddle\n\nA [long link to another section](#there).\n\n## There\n\nEnd.",
]
styles = [(380,1,"light",0), (1180,1,"dark",0), (470,1.6,"light",3), (870,1.3,"dark",3)]


def render(exe, dest):
    assert os.environ["MAC_SLOT_HELD"]
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root/"profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
        for j, (width, zoom, theme, family) in enumerate(styles):
            for i, body in enumerate(cases):
                note = root/("case.mdx" if i == 6 else "case.md")
                note.write_text(body)
                file = dest/f"{j}-{i}.png"
                args = ["--side"] if i == 8 else []
                subprocess.run([exe, "--headless-render", note, file, "--width", str(width),
                    "--height", "720", "--zoom", str(zoom), "--theme", theme, "--colors", str(family), *args],
                    env=env, capture_output=True, timeout=15, check=True)
                with Image.open(file) as page:
                    assert page.width >= width and page.height >= 720
                    if not i:
                        print(width, zoom, theme, family, page.size, flush=True)
            w = min(width, 620)
            h = round(720*w/width)
            for start in (0, 5):
                board = Image.new("RGB", (w*3+12, (h+24)*2), "#777777")
                for i in range(start, start+5):
                    with Image.open(dest/f"{j}-{i}.png") as page:
                        x, y = (i-start)%3*(w+4), (i-start)//3*(h+24)
                        board.paste(page.convert("RGB").resize((w,h), Image.Resampling.LANCZOS), (x,y+20))
                        ImageDraw.Draw(board).text((x+4,y+2), f"{j}-{i}", "white")
                board.save(dest/f"sheet-{j}-{start}.png")


if __name__ == "__main__":
    render(sys.argv[1], Path(sys.argv[2]))
