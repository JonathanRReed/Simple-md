"""Compare GitHub's README markup with exports of the same Markdown blobs."""
import base64
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from lxml import html

assert os.environ["MAC_SLOT_HELD"]
binary = Path(sys.argv[1]).resolve()
root = Path("build/readmes").resolve()
root.mkdir(exist_ok=True, parents=True)
tags = {
    "a": "a[not(@aria-hidden)]", "img": "img", "list": "ul|.//ol",
    "align": "*[@align or contains(@style,'text-align')]", "br": "br",
    "strong": "strong", "quote": "blockquote", "em": "em", "details": "details",
    "heading": "h1|.//h2|.//h3", "pre": "pre", "kbd": "kbd", "table": "table",
}


def counts(path):
    doc = html.parse(str(path)).xpath("//article")[0]
    return {key: len(doc.xpath(".//" + expr)) for key, expr in tags.items()}


differences = Counter()
for line in Path("pkg/page/readmes.tsv").read_text().splitlines():
    repo, sha = line.split()
    api = ["gh", "api", "repos/" + repo + "/readme"]
    source = root / (sha + ".md")
    reference = root / (sha + ".github.html")
    output = root / (sha + ".ours.html")
    if not reference.exists():
        data = json.loads(subprocess.check_output(api))
        if data["sha"] != sha:
            print(repo, "changed, cannot compare")
            continue
        source.write_bytes(base64.b64decode(data["content"]))
        reference.write_bytes(subprocess.check_output(api + ["-H", "Accept: application/vnd.github.html+json"]))
    raw = source.read_bytes()
    assert hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == sha
    subprocess.run([binary, "--headless-render", source, output, "--html"], check=True)
    a, b = counts(reference), counts(output)
    changed = [key for key in tags if a[key] != b[key]]
    differences.update(changed)
    print(repo, *changed)
print(differences)
