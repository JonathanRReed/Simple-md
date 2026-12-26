"""Compares our HTML for real pages with what github.com showed for them.
  python3 -I pages.py MDBENCH FOLDER [show]
The folder has NAME.md and NAME.html, as the old app's test/corpus/snapshots does. Compared are the visible
words with their blocks, spans, link targets and anchors. GitHub's own decoration is taken out first."""
import glob, os, re, subprocess, sys
from html.parser import HTMLParser

BLOCKS = set("p h1 h2 h3 h4 h5 h6 ul ol li blockquote pre table tr th td hr details summary div section dl dt dd center".split())
KEPT = set("p h1 h2 h3 h4 h5 h6 ul ol li blockquote pre table tr th td hr em strong del code a img br".split())
VOID = set("img br hr input source col wbr meta link".split())


class Page(HTMLParser):
    def __init__(self, ours):
        super().__init__(convert_charrefs=True)
        self.ours, self.out, self.skip, self.pre, self.stack = ours, [], 0, 0, []
        self.anchors = []

    def word(self, text):
        if self.pre:
            # Colored code is cut into spans, so only its characters count.
            if self.out and self.out[-1].startswith("CODE:"):
                self.out[-1] += "".join(text.split())
            else:
                self.out.append("CODE:" + "".join(text.split()))
            return
        for w in text.split():
            self.out.append(w)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        gone = tag in ("svg", "style", "script", "title") or "anchor" == cls or "zeroclipboard" in cls or "octicon" in cls or "footnote-backref" in cls or a.get("id") == "footnote-label" or "markdown-alert-title" in cls
        if self.skip:
            if tag not in VOID:
                self.stack.append((tag, 0)); self.skip += 1
            return
        if gone and tag not in VOID:
            if tag == "a" and cls == "anchor":
                self.anchors.append((a.get("id") or "").replace("user-content-", ""))
            self.stack.append((tag, 0)); self.skip = 1
            return
        if self.ours and re.fullmatch("h[1-6]", tag) and a.get("id"):
            self.anchors.append(a["id"])
        if tag not in VOID:
            self.stack.append((tag, 1))
        if tag == "g-emoji" or tag == "math-renderer" or self.pre:
            return
        if tag == "span" and cls.startswith("math"):
            self.out.append("$$" if "display" in cls else "$")
        if tag in KEPT:
            self.out.append(f"<{tag}>")
        if tag == "pre":
            self.pre += 1

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                for name, seen in self.stack[i:][::-1]:
                    if self.skip:
                        self.skip -= 1
                    elif name == "pre":
                        self.pre -= 1
                    if seen and name in ("em", "strong", "del", "code", "a") and not self.pre:
                        self.out.append(f"</{name}>")
                del self.stack[i:]
                return

    def handle_data(self, data):
        if not self.skip:
            self.word(data)


def tokens(html, ours):
    p = Page(ours)
    p.feed(html)
    text = " ".join(w.replace("$", " ").replace("`", " ") for w in p.out)
    text = re.sub(r"<(/?)a>", r"<\1a>", " ".join(text.split()))
    # GitHub puts a link around every image.
    text = re.sub(r"<a> ((?:<img> ?)+)</a>", r"\1", text)
    return " ".join(text.split()).split(" "), p.anchors


def main():
    bench, folder = sys.argv[1:3]
    show = len(sys.argv) > 3
    good = pages = 0
    for md in sorted(glob.glob(os.path.join(folder, "*.md"))):
        name = os.path.basename(md)[:-3]
        want, want_ids = tokens(open(md[:-3] + ".html", encoding="utf-8").read(), False)
        got, got_ids = tokens(subprocess.run([bench, "html", md, "github"], stdout=subprocess.PIPE).stdout.decode(), True)
        got_ids = subprocess.run([bench, "outline", md], stdout=subprocess.PIPE).stdout.decode().split("\n")[:-1]
        pages += 1
        if open(md, "rb").read(3) == b"---":
            # GitHub shows frontmatter as a table, we as code.
            want, got = (w[next(i for i, t in enumerate(w) if re.match("<h[1-6]>", t)):] for w in (want, got))
        if want == got and want_ids == got_ids:
            good += 1
            continue
        i = next((i for i, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
        k = next((i for i, (a, b) in enumerate(zip(want_ids, got_ids)) if a != b), min(len(want_ids), len(got_ids)))
        print(f"{name}: words {'same' if want == got else i}/{len(want)}, anchors {'same' if want_ids == got_ids else k}/{len(want_ids)}")
        if show:
            if want != got:
                print("   github:", " ".join(want[max(0, i - 6):i + 14])[:300]); print("   ours:  ", " ".join(got[max(0, i - 6):i + 14])[:300])
            if want_ids != got_ids:
                print("   github:", want_ids[k:k + 3]); print("   ours:  ", got_ids[k:k + 3])
    print(f"{good} of {pages} pages the same")


main()
