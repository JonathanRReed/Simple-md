"""Compare only the three open galleries that took over a second in the first draw."""
import argparse
from base64 import b64decode
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
from statistics import median
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from lxml import html
from PIL import Image

PAGES = {
    "the-guild-org/the-guild-website": ("website/src/hive/documentation/content/blog/graphqlconf-2023-recap/index.mdx", 6),
    "graphql/graphql.github.io": ("src/content/blog/2026-09-08-one-year-of-the-ambassador-program/index.mdx", 5),
    "shuding/nextra": ("docs/app/showcase/page.mdx", 46),
}


def export(binary, project, note):
    with TemporaryDirectory() as tmp:
        out = Path(tmp) / "article.html"
        env = dict(os.environ, SIMPLEMD_BLOOD_HOME=tmp, SIMPLEMD_BLOOD_EDIT_ONLY=str(project))
        start = monotonic()
        subprocess.run([binary, "--headless-render", note, out, "--html"], check=True, env=env, timeout=20)
        elapsed = (monotonic() - start) * 1000
        doc = html.parse(str(out), parser=html.HTMLParser(encoding="utf8", huge_tree=True, no_network=True))
        pixels = []
        for image in doc.xpath("//article//img"):
            prefix, encoded = image.get("src").split(",", 1)
            assert prefix == "data:image/png;base64"
            with Image.open(BytesIO(b64decode(encoded, validate=True))) as im:
                pixels.append((im.size, image.get("alt"), sha256(im.convert("RGBA").tobytes()).hexdigest()))
        return elapsed, out.stat().st_size, pixels


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("base", type=Path)
    ap.add_argument("final", type=Path)
    args = ap.parse_args()
    manifest = {tuple(row.split("\t")[1:4:2]) for row in (args.root / "pages.tsv").read_text().splitlines()
                if row.startswith("open\t")}
    print("Load", os.getloadavg(), flush=True)
    for repo, (path, expected) in PAGES.items():
        assert (repo, path) in manifest
        project = args.root.resolve() / repo
        note = project / path
        raw = note.read_bytes()
        times = [[], []]
        sizes = [0, 0]
        reference = None
        for i in range(8):
            for j in (i % 2, 1 - i % 2):
                ms, size, pixels = export((args.base, args.final)[j].resolve(), project, note)
                if reference is None:
                    reference = pixels
                assert pixels == reference and len(pixels) == expected and note.read_bytes() == raw
                if i >= 2:
                    times[j].append(round(ms, 2))
                    sizes[j] = size
        print(repo, expected, [median(t) for t in times], sizes, times, flush=True)
