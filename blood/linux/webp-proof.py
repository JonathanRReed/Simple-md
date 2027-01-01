"""Run with Ubuntu's WebP loader and Pillow installed, against the packaged CLI."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from lxml import html
from PIL import Image

assert sys.platform == "linux" and os.environ["MAC_SLOT_HELD"]
with TemporaryDirectory() as d:
    root = Path(d)
    image = root / "small.webp"
    Image.new("RGB", (25, 16), "blue").save(image, lossless=True)
    large = root / "large.webp"
    large.write_bytes(image.read_bytes())
    with large.open("ab") as f:
        f.truncate(25 * 1024 * 1024 + 1)
    (root / "alias.webp").symlink_to(image)
    doc = root / "page.mdx"
    doc.write_text("![Read](small.webp)\n\n![Large](large.webp)\n\n![Link](alias.webp)")
    out = root / "output.html"
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=d)
    subprocess.run([sys.argv[1], "--headless-render", doc, out, "--html"], env=env, check=True, timeout=5)
    assert html.parse(str(out)).xpath("//article//img/@alt") == ["Read"]
    print("Local WebP, byte limit and refused link passed.")
