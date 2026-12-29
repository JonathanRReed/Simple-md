"""Run the original static checker on the frozen paths, once per build."""
from collections import Counter
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote

assert os.environ["MAC_SLOT_HELD"]
before, after = [Path(arg).resolve(strict=True) for arg in sys.argv[1:]]
root = Path("build/pages-trial").resolve()
root.mkdir(parents=True, exist_ok=True)
manifest = Path("pkg/page/mdx-pages.tsv").read_text().splitlines()
rows = [row.split("\t") for row in manifest]
counts = Counter(r[0] for r in rows)
assert len(rows) == len({r[3] for r in rows}) == 50
assert len(counts) == 10 and set(counts.values()) == {5}
inputs = root / "inputs"
inputs.mkdir(exist_ok=True)
for i, (repo, sha, path, blob) in enumerate(rows):
    file = inputs / f"{i}.mdx"
    if not file.exists():
        url = f"https://raw.githubusercontent.com/{repo}/{sha}/{quote(path)}"
        data = subprocess.check_output(["curl", "-gfsS", "--retry", "3", "--max-time", "20",
                                        "--max-filesize", "5000", url])
        file.write_bytes(data)
    raw = file.read_bytes()
    assert hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == blob

# Each directory gets its own copy of the same inputs. The old checker
# refuses to overwrite an export and checks source bytes after both renders.
checker = Path("pkg/page/proof/static.py").resolve()
for name, binary in (("before", before), ("after", after)):
    target = root / name
    corpus = target / "build/corpus"
    corpus.mkdir(parents=True)
    path = target / "pkg/page/mdx-static.tsv"
    path.parent.mkdir(parents=True)
    path.write_text("".join(f"held\t{repo}\t{sha}\t{file}\n" for repo, sha, file, _ in rows))
    for file in inputs.glob("*.mdx"):
        (corpus / file.name).write_bytes(file.read_bytes())
    print(name, os.getloadavg(), flush=True)
    with (target / "checks.log").open("x") as log, (target / "renders.log").open("x") as renders:
        subprocess.run([sys.executable, "-B", checker, "held", "--render", binary],
                       cwd=target, stdout=log, stderr=renders, check=True)
    for i in range(len(rows)):
        for theme in ("light", "dark"):
            png = (corpus / f"{i}-{theme}.png").read_bytes()
            assert png[:8] == b"\x89PNG\r\n\x1a\n" and png[16:24] == bytes.fromhex("000005f0000008c0")
        assert (corpus / f"{i}.mdx").read_bytes() == (inputs / f"{i}.mdx").read_bytes()
    print(name, len(rows), "pages for review", flush=True)
