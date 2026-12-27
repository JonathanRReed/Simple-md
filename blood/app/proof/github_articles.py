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
from urllib.parse import quote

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


class Events(HTMLParser):
    """Keep neighboring events so a wrapper must match its entire contents."""

    def __init__(self, source):
        super().__init__()
        self.items = []
        self.ignore = 0
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attributes):
        if tag in {"svg", "style", "script"}:
            self.ignore += 1
        if not self.ignore:
            self.items.append((tag, dict(attributes)))

    def handle_endtag(self, tag):
        if not self.ignore:
            self.items.append(("/"+tag, {}))
        elif tag in {"svg", "style", "script"}:
            self.ignore -= 1

    def handle_data(self, text):
        if not self.ignore:
            self.items.append(("#", text))


def image_self_link(attrs, following):
    # GitHub wraps unlinked pictures, including Camo proxies, in a new-tab link.
    if attrs.get("target") != "_blank" or "noopener" not in attrs.get("rel", "").split():
        return False
    if len(following) != 2 or following[0][0] != "img" or following[1][0] != "/a":
        return False
    href = attrs.get("href", "")
    src = following[0][1].get("src")
    if href and href == src:
        return True
    match = re.match(r"^(/[^/]+/[^/]+)/blob/([0-9a-f]{40}/.+)$", href)
    return bool(match and f"{match[1]}/raw/{match[2]}" == src)


def heading_permalink(attrs, following):
    href = attrs["href"]
    if not href.startswith("#") or following[:1] != [("/a", {})]:
        return False
    # Picture-only headings have no slug.
    target = "user-content-" + href[1:] if href != "#" else ""
    return "anchor" in attrs.get("class", "").split() and attrs.get("id") == target


def link_target(url):
    # Encode literal IRI characters. Never decode reserved bytes such as %2F.
    return quote(url, safe="!#$%&'()*+,/:;=?@[]~")


def footnote_targets(events):
    # IDs contain a GitHub render nonce or a source offset. Compare the
    # destination's position, so a dangling or swapped reference still fails.
    targets = {}
    counts = Counter()
    for tag, attrs in events:
        if tag == "a" and "data-footnote-ref" in attrs:
            kind = "mention"
        elif tag == "li" and attrs.get("id", "").startswith(("user-content-fn-", "note:")):
            kind = "note"
        else:
            continue
        if attrs.get("id"):
            counts[kind] += 1
            targets["#"+attrs["id"]] = (kind, counts[kind])
    return targets


def footnote_label(tag, attrs, following):
    return (tag == "h2" and attrs.get("id") == "footnote-label"
            and "sr-only" in attrs.get("class", "").split()
            and following == [("#", "Footnotes"), ("/h2", {})])


def diagram_spinner(tag, attrs, following, loader):
    return (loader and tag == "span" and "sr-only" in attrs.get("class", "").split()
            and following == [("#", "Loading"), ("/span", {})])


def placeholder(attrs, following):
    if attrs.get("role") != "img" or "aria-label" not in attrs:
        return None
    caption = attrs["aria-label"]
    if following != [("#", caption), ("/span", {})]:
        return None
    if "data-empty-alt" in attrs and caption == "Picture unavailable":
        return ""
    return caption


def task_state(attrs):
    if attrs.get("type") == "checkbox" and "task-list-item-checkbox" in attrs.get("class", "").split():
        return "☑ " if "checked" in attrs else "☐ "
    return ""


def formula(tag, attrs):
    if tag == "math-renderer":
        return {"js-inline-math": "$", "js-display-math": "$$"}.get(attrs.get("class"))
    if tag == "code":
        return {"math-inline": "$", "math-display": "$$"}.get(attrs.get("class"))


def code_wrapper(events, i):
    # Only a single wrapper around the entire block is optional.
    if events[i][0] == "code":
        return events[i-1][0] == "pre"
    return i+1 < len(events) and events[i+1][0] == "/pre"


def preformatted(attrs, lines):
    # GitHub includes the final source newline in unhighlighted Markdown
    # fences and the raw Mermaid fallback. Do not trim authored blank lines.
    body = "".join(lines)
    if "notranslate" in attrs.get("class", "").split() or attrs.get("aria-label") == "Raw mermaid code":
        return body.removesuffix("\n")
    return body


def semantics(source):
    events = Events(source).items
    targets = footnote_targets(events)
    parts = {key: [] for key in ("headings","links","images","tables","code","lists","text")}
    text = parts["text"]
    pre = None
    loader = 0
    skip = 0
    for i, (tag, attrs) in enumerate(events):
        if i < skip:
            continue
        if tag == "#":
            text.append(attrs)
            if pre is not None:
                pre.append(attrs)
            continue
        following = events[i+1:i+3]
        if tag == "span" and (loader or "js-render-enrichment-loader" in attrs.get("class","").split()):
            loader += 1
        elif tag == "/span" and loader:
            loader -= 1
        if footnote_label(tag, attrs, following) or diagram_spinner(tag, attrs, following, loader):
            skip = i+2
            continue
        if tag in {"p","br","li","tr","th","td","pre","blockquote"} or re.fullmatch("h[1-6]",tag):
            text.append(" ")
        if re.fullmatch("h[1-6]",tag):
            parts["headings"].append(tag)
        if tag == "a" and "href" in attrs and not heading_permalink(attrs, following):
            if not image_self_link(attrs, following):
                href = attrs["href"]
                if "data-footnote-ref" in attrs or "data-footnote-backref" in attrs:
                    parts["links"].append(targets.get(href, href))
                else:
                    parts["links"].append(link_target(href))
        if tag == "img":
            parts["images"].append(attrs.get("alt",""))
        if tag == "span":
            label = placeholder(attrs, following)
            if label is not None:
                parts["images"].append(label)
                skip = i+3
                continue
        if tag == "input":
            text.append(task_state(attrs))
        if tag in {"table","tr","th","td"}:
            parts["tables"].append(tag)
        if tag in {"ol","ul","li","/ol","/ul","/li"}:
            parts["lists"].append(tag)
        # GitHub highlights directly in pre or in pre > code. Keep the exact
        # code apart from one terminal line break, including indentation.
        if tag == "pre":
            pre_attrs = attrs
            pre = []
        elif tag == "/pre" and pre is not None:
            parts["code"].append(("pre", preformatted(pre_attrs, pre)))
            pre = None
        elif pre is not None:
            if tag in {"code", "/code"} and not code_wrapper(events, i):
                parts["code"].append(tag)
        else:
            delim = formula(tag, attrs)
            if delim and len(following) == 2 and following[0][0] == "#" and following[1][0] == "/"+tag:
                words = following[0][1]
                if tag == "code":
                    words = delim+words+delim
                text.append(words)
                parts["code"].append(("math", delim))
                skip = i+3
            elif tag == "code":
                parts["code"].append(tag)
    parts["text"] = " ".join("".join(text).split())
    return parts


def differences(expected, actual):
    return [key for key in expected if expected[key] != actual[key]]


def gaps(reference, exported):
    return differences(semantics(reference), semantics(exported))


def pinned_file_link(link, item):
    # Diagnostic only. Keep every omitted target in the link comparison.
    repo = item.get("canonicalRepo", item["repo"])
    return isinstance(link, str) and link.startswith((f"/{repo}/blob/{item['commit']}/",
                                                     f"/{repo}/tree/{item['commit']}/"))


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

    anchor = '<a class="anchor" id="user-content-a" href="#a"></a>'
    assert not gaps(anchor, "")
    assert not gaps('<a class="anchor" id="" href="#"></a>', "")
    assert "links" in gaps(anchor.replace("#a", "#b"), "")
    assert "links" in gaps(anchor.replace("</a>", "words</a>"), "words")
    assert "links" in gaps('<a href="/a/b/blob/rev/x">x</a>', "x")
    # Each equivalent pair has a near miss that must still be detected.
    for src, href in [
        ("https://camo.githubusercontent.com/a", "https://camo.githubusercontent.com/a"),
        ("https://example.org/x", "https://example.org/x"),
        ("/a/b/raw/"+"1"*40+"/x", "/a/b/blob/"+"1"*40+"/x"),
    ]:
        image = f'<img src="{src}" alt="one">'
        wrapper = f'<a target="_blank" rel="noopener noreferrer" href="{href}">{image}</a>'
        assert not gaps(wrapper, image)
        assert "links" in gaps(wrapper.replace('href="', 'href="wrong'), image)
        assert "links" in gaps(wrapper.replace("</a>", "word</a>"), image)
        assert "images" in gaps(wrapper, "")
    assert not gaps('<a href="/✓">a</a>', '<a href="/%E2%9C%93">a</a>')
    assert "links" in gaps('<a href="/a%2Fb">a</a>', '<a href="/a/b">a</a>')

    label = '<h2 class="sr-only" id="footnote-label">Footnotes</h2>'
    assert not gaps(label, "")
    assert gaps(label.replace("Footnotes", "Chapter"), "") == ["headings","text"]
    note = '<a id="r" data-footnote-ref href="#note:1">1</a><li id="note:1">body<a data-footnote-backref href="#r">↩</a></li>'
    assert not gaps(note, note.replace("note:1", "user-content-fn-x-123"))
    assert "links" in gaps(note, note.replace("#note:1", "#note:2"))
    assert "links" in gaps(note, note.replace("#r", "#s"))
    loader = '<span class="js-render-enrichment-loader"><span class="sr-only">Loading</span></span>'
    assert not gaps(loader, "")
    assert "text" in gaps(loader.replace("Loading", "Loading books"), "")
    assert "text" in gaps('<span class="sr-only">Loading</span>', "")

    picture = '<span role="img" aria-label="cat">cat</span>'
    assert not gaps('<img alt="cat">', picture)
    assert "text" in gaps(picture.replace(">cat", ">cat lost"), '<img alt="cat">')
    assert "images" in gaps(picture, '<img alt="dog">')
    empty = picture.replace("cat", "Picture unavailable").replace("<span", "<span data-empty-alt")
    assert not gaps(empty, '<img alt="">')
    assert "images" in gaps(empty, '<img alt="Picture unavailable">')
    task = '<ul><li><input type="checkbox" checked class="task-list-item-checkbox"> buy</li></ul>'
    assert not gaps(task, '<ul><li>☑ buy</li></ul>')
    assert "text" in gaps(task, task.replace(" checked", ""))
    assert "lists" in gaps(task, '<ul>☑ buy</ul>')
    assert "lists" in gaps('<ul><li>a<ul><li>b</li></ul></li></ul>', '<ul><li>a</li></ul><ul><li>b</li></ul>')
    assert "text" in gaps('<li>one two</li>', '<li>one</li>')
    assert "links" in gaps('<a href="#a">a</a><a href="#a">a</a>', '<a href="#a">aa</a>')

    code = '<pre><code>  a b</code></pre>'
    assert not gaps('<pre>  <span>a</span> b</pre>', code)
    assert not gaps('<pre class="notranslate"><code>  a b\n</code></pre>', code)
    assert not gaps('<pre aria-label="Raw mermaid code">  a b\n</pre>', code)
    assert "code" in gaps(code, '<pre><code>  a</code> b</pre>')
    assert "code" in gaps(code, '<pre><code><code>  a b</code></code></pre>')
    for wrong in ["a b", "  a", "  a b\n"]:
        assert "code" in gaps(code, code.replace("  a b", wrong))
    assert "code" in gaps('<code>x</code>', 'x')
    for mode, delim in [("inline", "$"), ("display", "$$")]:
        equation = f'<math-renderer class="js-{mode}-math">{delim}x{delim}</math-renderer>'
        literal = f'<code class="math-{mode}">x</code>'
        assert not gaps(equation, literal)
        assert "text" in gaps(equation, literal.replace(">x", ">y"))
        assert "code" in gaps(equation, '<code>x</code>')


if __name__ == "__main__":
    probes()
    exe = Path(sys.argv[1]).resolve()
    manifest = json.loads((corpus/"manifest.json").read_text())
    receipts = {item["id"]:item for item in json.loads((corpus/"receipts.json").read_text())}
    counts = Counter()
    files_only = 0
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
            expected = semantics(extract(ref.decode()))
            actual = semantics(exported)
            diff = differences(expected, actual)
            if "links" in diff:
                other = [link for link in expected["links"] if not pinned_file_link(link, item)]
                if other == actual["links"]:
                    files_only += 1
            counts.update(diff)
            print(name, *diff)
    print(len(manifest), "articles compared. Differences by category", dict(counts))
    print(files_only, "link differences involve only omitted repository paths.")
    print("The counts include these intentional differences.")
    print("  Local paths stay private. Stripped SVG can leave an empty link on GitHub.")
    print("  The light export omits dark-only pictures. Offline placeholders retain alt text.")
    print("  Nested YAML stays literal, including quotes and extra source lines.")
    print("  Formulas retain TeX escapes and subscripts without running a web renderer.")
