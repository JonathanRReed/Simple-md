"""Read the two saved static.py runs. Report only totals for the reviewed subset."""
import hashlib
from pathlib import Path
import re

from lxml import html


def verify(name):
    manifest = Path("pkg/page/mdx-static.tsv").read_text().splitlines()
    pinned = {i for i, line in enumerate(manifest) if line.startswith("held\t")}
    results = {}
    folder = Path("build/corpus-" + name)
    for line in Path(f"build/held-{name}.log").read_text().splitlines():
        match = re.fullmatch(r"(\d+) ([0-9a-f]{12}) (.+)", line)
        if not match:
            continue
        index, key, flag = match.groups()
        i = int(index)
        assert i in pinned and i not in results
        raw = (folder / f"{i}.mdx").read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        assert digest[:12] == key
        assert all((folder / f"{i}-{theme}.png").stat().st_size > 0 for theme in ["light", "dark"])
        ok = flag == "review"
        if ok:
            article = html.parse(str(folder / f"{i}.html")).xpath("//article")[0]
            for tag in article.xpath(".//details"):
                tag.drop_tree()
            text = " ".join(article.itertext())
            # Require fence captions even when the words and code match.
            for info in re.findall(r"^ *(?:```|~~~)(.*)$", raw.decode(), re.M):
                for label in re.findall(r'''(?:title=|file=)(?:"([^"]+)"|'([^']+)'|(\S+))|\[([^\]]+)\]''', info):
                    if "".join(label) not in text:
                        ok = False
            if re.search(r"Line \d+:|Missing |unavailable|Generated list", text):
                ok = False
        results[i] = digest, ok
    assert len(pinned) == 50 and pinned == results.keys()
    print(name, len(results), "complete", sum(x[1] for x in results.values()), "review candidates with matching filenames")
    return results


before = verify("before")
after = verify("after")
assert all(before[i][0] == after[i][0] for i in before)
print(len(before), "paired", sum(before[i][1] for i in before), sum(after[i][1] for i in before))
