"""Linux HTML export: inspect every decoded pixel, reuse and compression fallback."""
import argparse
from base64 import b64decode
from io import BytesIO
import os
from random import Random
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from lxml import html
from PIL import Image


def render(binary, root, raw):
    note = root / "article.mdx"
    note.write_text(raw)
    dest = root / "article.html"
    dest.unlink(missing_ok=True)
    env = dict(os.environ, SIMPLEMD_BLOOD_HOME=str(root / "profile"), SIMPLEMD_BLOOD_EDIT_ONLY=str(root))
    subprocess.run([binary, "--headless-render", note, dest, "--html"], check=True, timeout=15, env=env)
    assert note.read_text() == raw
    a = html.parse(str(dest), parser=html.HTMLParser(huge_tree=True)).xpath("//article")[0]
    return [(p.get("alt"), b64decode(p.get("src").split(",")[1])) for p in a.xpath(".//img")]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("--full-budget", action="store_true")
    args = ap.parse_args()
    with TemporaryDirectory() as d:
        root = Path(d)
        image = Image.frombytes("RGB", (640, 400), bytes(Random(41).choices([0, 255], k=640*400*3)))
        image.paste("#0077dd", (80, 90, 110, 140))
        image.save(root / "map.png")
        raw = "![One](map.png)\n\n![Two](map.png)"
        a, b = render(args.binary, root, raw)
        assert a[0] == "One" and b[0] == "Two" and a[1] == b[1]
        assert Image.open(BytesIO(a[1])).convert("RGB").tobytes() == image.tobytes()
        # zlib FLEVEL is in the top two bits of the second IDAT payload byte.
        assert a[1][a[1].index(b"IDAT") + 5] >> 6 == 0
        print("Fast PNG compression preserved the pixels, order and repeated image.")
        if args.full_budget:
            # The faster stream would exceed the 128 MiB budget. The denser
            # stream for this same image fits. Use only on a disposable host.
            count = (128 << 20) // (4 * ((len(a[1]) + 2) // 3)) + 1
            pictures = render(args.binary, root, "![One](map.png)\n\n" * count)
            assert len(pictures) == count
            assert len(pictures[0][1]) < len(a[1])
            assert Image.open(BytesIO(pictures[0][1])).convert("RGB").tobytes() == image.tobytes()
            print("Recompressed", count, "appearances instead of dropping pictures.")
