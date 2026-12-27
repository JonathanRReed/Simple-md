"""Offline semantic comparison. Report differences without updating the pinned files."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

corpus = Path(__file__).resolve().parents[3]/"app/test/corpus"
article = re.compile(r'<article\b[^>]*class="[^"]*\bmarkdown-body\b[^"]*"[^>]*>.*?</article>', re.S)


def extract(page):
    if re.search(r'"richTextTruncated"\s*:\s*true', page):
        raise ValueError("Truncated article")
    direct = article.findall(page)
    if len(direct) == 1:
        return direct[0]
    for script in re.findall(r'<script\b[^>]*type="application/json"[^>]*>(.*?)</script>',page,re.S):
        try:
            todo = [json.loads(script)]
        except ValueError:
            continue
        while todo:
            item = todo.pop()
            if isinstance(item, list):
                todo.extend(item)
            elif isinstance(item, dict):
                raw = item.get("richText")
                if isinstance(raw, str):
                    found = article.findall(raw)
                    if len(found) == 1:
                        return found[0]
                todo.extend(item.values())
    raise ValueError("Missing article")


class Semantics(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.parts = {key: [] for key in ("headings","links","images","tables","code","lists","text")}
        self.ignore = 0
        self.feed(source)
        self.close()
        self.parts["text"] = " ".join("".join(self.parts["text"]).split())

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag in {"svg","style","script"}:
            self.ignore += 1
        if self.ignore:
            return
        if tag in {"p","br","li","tr","th","td","pre","blockquote"} or re.fullmatch("h[1-6]",tag):
            self.parts["text"].append(" ")
        if re.fullmatch("h[1-6]",tag):
            self.parts["headings"].append(tag)
        if tag == "a" and "anchor" not in attrs.get("class","").split() and "href" in attrs:
            self.parts["links"].append(attrs["href"].replace("#user-content-","#"))
        if tag == "img" or attrs.get("role") == "img":
            self.parts["images"].append(attrs.get("alt",attrs.get("aria-label","")))
        for group, tags in (("tables",{"table","tr","th","td"}),("lists",{"ol","ul","li"}),("code",{"pre","code"})):
            if tag in tags:
                self.parts[group].append(tag)

    def handle_endtag(self, tag):
        if tag in {"svg","style","script"} and self.ignore:
            self.ignore -= 1

    def handle_data(self, text):
        if not self.ignore:
            self.parts["text"].append(text)


def gaps(reference, exported):
    expected = Semantics(reference).parts
    actual = Semantics(exported).parts
    return [key for key in expected if expected[key] != actual[key]]


def probes():
    sample = '<article class="markdown-body entry-content"><p>pinned</p></article>'
    assert extract("<main>"+sample+"</main>") == sample
    payload = json.dumps({"data":[{"richText":sample}]})
    assert extract('<script type="application/json">'+payload+'</script>') == sample
    for bad in ["<main></main>", sample[:-1], '{"richTextTruncated":true}'+sample]:
        try:
            extract(bad)
        except ValueError:
            continue
        raise AssertionError("Accepted missing or truncated content")
    assert not gaps(sample,"<article><p> pinned </p></article>")
    assert gaps(sample,"<article><h1>other</h1></article>") == ["headings","text"]
    assert gaps('<a href="a">a</a>', '<a href="b">a</a>') == ["links"]


if __name__ == "__main__":
    probes()
    exe = Path(sys.argv[1]).resolve()
    manifest = json.loads((corpus/"manifest.json").read_text())
    receipts = {item["id"]:item for item in json.loads((corpus/"receipts.json").read_text())}
    counts = Counter()
    assert manifest and {item["id"] for item in manifest} == receipts.keys()
    with tempfile.TemporaryDirectory(dir=exe.parent) as temp:
        for item in manifest:
            name = item["id"]
            pinned = corpus/"snapshots"/name
            src = (pinned.parent/(name+".md")).read_bytes()
            ref = (pinned.parent/(name+".html")).read_bytes()
            assert sha256(src).hexdigest() == receipts[name]["sourceSha256"], name
            assert sha256(ref).hexdigest() == receipts[name]["referenceSha256"], name
            path = Path(temp)/(name+".md")
            path.write_bytes(src)
            out = Path(temp)/(name+".html")
            subprocess.run([exe,"export",path,"--format=html","-o",out],check=True,timeout=15)
            exported = out.read_text().partition("<article>")[2].partition("</article>")[0]
            assert exported, name
            diff = gaps(extract(ref.decode()),exported)
            counts.update(diff)
            print(name, *diff)
    print(len(manifest), "articles compared. Differences by category", dict(counts))
