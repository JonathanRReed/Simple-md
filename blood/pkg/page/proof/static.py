"""Run from blood in mac-slot. Fetch only the frozen source files on request."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

from lxml import html

assert os.environ["MAC_SLOT_HELD"]


def inspect(source, output):
    article = html.parse(str(output)).xpath("//article")[0]
    assert not article.xpath(".//script|.//iframe|.//embed|.//object|.//button|.//style")
    assert all(u.startswith("data:image/png;base64,") for u in article.xpath(".//@src"))
    for tag in article.xpath(".//details"):
        tag.drop_tree()
    text = " ".join(article.itertext())
    raw = re.sub(r"\A---\r?\n.*?\n---\r?\n", "", source, flags=re.S)
    fences = re.findall(r"^ *```[^\n]*\n(.*?)^ *```", raw, flags=re.S | re.M)
    body = re.sub(r"^ *```[^\n]*\n.*?^ *```", "", raw, flags=re.S | re.M)
    tags = sorted(set(re.findall(r"<([A-Z][\w.]*)", body)))
    reasons = []
    if tags:
        reasons.append(",".join(tags))
    if re.search(r"!\[|<img|<picture", body):
        reasons.append("picture")
    if re.search(r"(^import |^export |\{[^}]*\})", body, flags=re.M):
        reasons.append("module or expression")
    if re.search(r"Line \d+:|unavailable|Missing ", text):
        reasons.append("fallback")
    flat = lambda value: "".join(value.split())
    code = flat("".join(article.xpath(".//pre//text()")))
    for fence in fences:
        if flat(fence) not in code:
            reasons.append("code")
    body = re.sub(r"\]\([^)]+\)", "]", body)
    body = re.sub(r"<[^>]+>", " ", body)
    words = re.findall(r"[^\W_]+", text.casefold())
    pos = 0
    for word in re.findall(r"[^\W_]+", body.casefold()):
        try:
            pos = words.index(word, pos) + 1
        except ValueError:
            reasons.append("check " + word)
            break
    return "; ".join(reasons) or "review"


if __name__ == "__main__":
    root = Path("build/corpus").resolve()
    root.mkdir(parents=True, exist_ok=True)
    parser = argparse.ArgumentParser()
    parser.add_argument("split", choices=["dev", "held"])
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--render", type=Path)
    args = parser.parse_args()

    manifest = Path("pkg/page/mdx-static.tsv").read_text().splitlines()
    for i, row in enumerate(manifest):
        split, repo, commit, path = row.split("\t")
        if split != args.split:
            continue
        file = root / f"{i}.mdx"
        if args.fetch and not file.exists():
            url = f"https://raw.githubusercontent.com/{repo}/{commit}/{quote(path)}"
            data = subprocess.check_output(["curl", "-fsS", "--max-time", "15", "--max-filesize", "5000", url])
            file.write_bytes(data)
        raw = file.read_bytes()
        output = file.with_suffix(".html")
        if args.render:
            for dest, options in [(output, ["--html"])] + [
                (root / f"{i}-{theme}.png", ["--width", "760", "--height", "1120", "--theme", theme])
                for theme in ["light", "dark"]
            ]:
                if dest.exists():
                    raise FileExistsError(dest)
                subprocess.run([args.render.resolve(), "--headless-render", file, dest, *options], check=True, timeout=20)
        assert file.read_bytes() == raw
        print(i, hashlib.sha256(raw).hexdigest()[:12], inspect(raw.decode(), output))
